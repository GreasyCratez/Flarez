// Flarez - a drone machine for the MPC, by GreasyCratez.
//
// Signal flow (fz_engine.h): four banks of five free saws, two noise boxes and two playable oscillators
//   -> eight channel pan mixer -> two 12 dB filters and distortion -> two effect slots with one shared reverb -> Master.
// Parameters and programs: tools/spec.py, tools/programs.py (they write fz_params.h).
//
// SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "fz_engine.h"

#include <algorithm>
#include <memory>

namespace {

class Flarez : public mpc::Plugin {
public:
    Flarez() : mpc::Plugin(makeInfo()), eng_(new fz::Engine())
    {
        for (int i = 0; i < kNumParams; ++i) {
            const ParamDef& d = kParams[i];
            mpc::Param p;
            if (d.kind == 2) {
                std::vector<std::string> names(d.choices, d.choices + d.numChoices);
                p = mpc::choiceParam(d.id, d.name, names, (int)d.def);
            } else
                p = mpc::floatParam(d.id, d.name, d.lo, d.hi, d.def, d.unit, d.digits);
            p.automatable = d.automate;
            addParam(p);
        }
        for (int k = 0; k < kNumPrograms; ++k)
            addProgram(kProgramNames[k], std::vector<float>(kPrograms[k], kPrograms[k] + kNumParams));
    }

    void prepare(double sampleRate, int) override { pull(); eng_->prepare(sampleRate); }
    void reset() override { pull(); eng_->reset(); for (int k = 0; k < 12; ++k) { sounding_[k] = false; left_[k] = 0; } }

    void process(mpc::ProcessContext& ctx) override
    {
        keys(ctx.numFrames, ctx.sampleRate);
        stick();
        pull();
        if (ctx.transport.valid && ctx.transport.tempoValid && ctx.transport.bpm > 1) eng_->bpm = (float)ctx.transport.bpm;
        eng_->transportPlaying = ctx.transport.valid && ctx.transport.playing && ctx.transport.ppqValid;
        if (eng_->transportPlaying) eng_->ppq = ctx.transport.ppqPos;
        float* left = ctx.outputs[0];
        float* right = ctx.outputs[1];
        int at = 0;
        for (int m = 0; m <= ctx.numMidiEvents; ++m) {
            const int until = m < ctx.numMidiEvents ? mpc::clamp(ctx.midi[m].sampleOffset, at, ctx.numFrames) : ctx.numFrames;
            if (until > at) eng_->process(left + at, right + at, until - at);
            at = until;
            if (m < ctx.numMidiEvents) {
                handle(ctx.midi[m]);
                report();
            }
        }
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        if (index < 0 || index >= kNumParams) return false;
        const char* f = kParams[index].fmt;
        if (!*f) return false;
        char b[32];
        auto seconds = [&](float s) {
            if (s < 0.9995f) std::snprintf(b, sizeof(b), "%.0f ms", (double)(s * 1000.f));
            else std::snprintf(b, sizeof(b), s < 9.95f ? "%.1f s" : "%.0f s", (double)s);
        };
        auto hertz = [&](float h) {
            if (h < 9.95f) std::snprintf(b, sizeof(b), "%.2f Hz", (double)h);
            else if (h < 999.5f) std::snprintf(b, sizeof(b), "%.0f Hz", (double)h);
            else std::snprintf(b, sizeof(b), "%.1f kHz", (double)(h / 1000.f));
        };
        auto note = [&](float m) {
            static const char* const n[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
            const int k = (int)std::floor(m + 0.5f), cents = (int)std::floor((m - (float)k) * 100.f + 0.5f);
            if (cents) std::snprintf(b, sizeof(b), "%s%d %+d", n[k % 12], k / 12 - 2, cents);
            else std::snprintf(b, sizeof(b), "%s%d", n[k % 12], k / 12 - 2);
        };
        if (!std::strncmp(f, "tune", 4)) note(fz::tuneMidi(f[4] - '1', v));
        else if (!std::strcmp(f, "npit")) note(fz::npitMidi(v));
        else if (!std::strcmp(f, "att")) seconds(fz::attSeconds(v));
        else if (!std::strcmp(f, "aatt")) seconds(fz::aattSeconds(v));
        else if (!std::strcmp(f, "rel")) seconds(fz::relSeconds(v));
        else if (!std::strcmp(f, "glide")) { if (v <= 0) std::snprintf(b, sizeof(b), "Off"); else seconds(fz::glideSeconds(v)); }
        else if (!std::strcmp(f, "nrate")) hertz(fz::nrateHz(v));
        else if (!std::strcmp(f, "lrate")) hertz(fz::lrateHz(v));
        else if (!std::strcmp(f, "srate")) hertz(fz::srateHz(v));
        else if (!std::strcmp(f, "cut")) hertz(fz::cutHz(v));
        else if (!std::strcmp(f, "div")) std::snprintf(b, sizeof(b), "/%d", fz::divOf(v));
        else if (!std::strcmp(f, "lwave")) {
            const int t = (int)(v + 0.5f);
            if (t <= 0) std::snprintf(b, sizeof(b), "Square");
            else if (t >= 100) std::snprintf(b, sizeof(b), "Triangle");
            else std::snprintf(b, sizeof(b), "Tri %d%%", t);
        } else if (!std::strcmp(f, "pan")) {
            const int t = (int)std::floor(v + 0.5f);
            if (!t) std::snprintf(b, sizeof(b), "C");
            else std::snprintf(b, sizeof(b), "%s %d", t < 0 ? "L" : "R", t < 0 ? -t : t);
        } else
            return false;
        out = b;
        return true;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Flarez";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('F', 'l', 'r', 'z');
        i.version = 2010;
        i.isInstrument = true;
        i.numInputs = 0;
        i.numOutputs = 2;
        return i;
    }
    void pull()
    {
        for (int i = 0; i < kNumParams; ++i) eng_->target[i] = get(i);
    }
    // parameters the engine moved itself (pad latch, Stop)
    void report()
    {
        if (!eng_->anyChanged) return;
        eng_->anyChanged = false;
        for (int i = 0; i < kNumParams; ++i)
            if (eng_->changed[i]) {
                eng_->changed[i] = false;
                set(i, eng_->target[i]);
                notifyHostParameterChanged(i);
            }
    }
    // The twelve plates and Stop. A screen button can't be trusted to report press and lift (on and off can arrive
    // inside one audio block), so a plate is a plain switch. Pad Latch on: tap on, tap off. Off: every tap plays a
    // short note and the plugin puts the switch back.
    void keys(int frames, double sampleRate)
    {
        const float sr = sampleRate > 1000 ? (float)sampleRate : 44100.f;
        const bool latch = getInt(p_latch) != 0;
        for (int k = 0; k < 12; ++k) {
            const bool on = getInt(p_plate1 + k) != 0;
            const bool tapped = on && !lamp_[k];
            lamp_[k] = on;
            if (latch) {
                left_[k] = 0;
                if (on != sounding_[k]) plate(k, on);
                continue;
            }
            if (tapped) {
                // long enough for the slower of the two attacks to be heard
                const float att = std::max(fz::aattSeconds(get(p_atka)), fz::aattSeconds(get(p_atkb)));
                left_[k] = held_[k] = (int)(sr * mpc::clamp(0.25f + 1.5f * att, 0.35f, 6.f));
                plate(k, true);
            }
            if (!sounding_[k]) continue;
            left_[k] -= frames;
            if (lamp_[k] && held_[k] - left_[k] > (int)(0.12f * sr)) putPlate(k, false);
            if (left_[k] <= 0) {
                plate(k, false);
                if (lamp_[k]) putPlate(k, false);
            }
        }
        if (getInt(p_stop) != 0) {
            pull();
            eng_->stop();
            report();
            releasePlates();
            set(p_stop, 0.f);
            notifyHostParameterChanged(p_stop);
        }
    }
    void plate(int k, bool down) { sounding_[k] = down; eng_->plate(k, down); }
    void putPlate(int k, bool on)
    {
        lamp_[k] = on;
        set(p_plate1 + k, on ? 1.f : 0.f);
        notifyHostParameterChanged(p_plate1 + k);
    }
    void releasePlates()
    {
        for (int k = 0; k < 12; ++k) {
            if (sounding_[k]) plate(k, false);
            if (getInt(p_plate1 + k) != 0) putPlate(k, false);
            lamp_[k] = false;
            left_[k] = 0;
        }
    }
    // The joystick springs back. On lift the MPC sends both axes to their far end (0), not to the default, so
    // "both at 0" means the finger left. A hair off centre first, then centre, so the screen redraws the stick.
    void stick()
    {
        const bool lifted = get(p_stkx) <= 0.001f && get(p_stky) <= 0.001f;
        if (!lifted && !recentre_) return;
        const float v = lifted ? 50.01f : 50.f;
        recentre_ = lifted;
        for (int i : {(int)p_stkx, (int)p_stky}) {
            set(i, v);
            notifyHostParameterChanged(i);
        }
    }
    void handle(const mpc::MidiEvent& e)
    {
        if (e.isNoteOn()) eng_->noteOn(e.note(), e.velocity() / 127.f);
        else if (e.isNoteOff()) eng_->noteOff(e.note());
        else if (e.isAllNotesOff()) { eng_->stop(); releasePlates(); }
    }

    std::unique_ptr<fz::Engine> eng_;
    bool lamp_[12] = {false}, sounding_[12] = {false}, recentre_ = false;
    int left_[12] = {0}, held_[12] = {0};
};

} // namespace

GC_PLUGIN_ENTRY(Flarez)
