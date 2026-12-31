// Flarez engine. SPDX-License-Identifier: MIT
//
// Signal flow:
//   4 drone banks (5 free saws) + 2 noise boxes + oscillators A, B  -> own envelopes
//   -> 8 channel pan mixer -> filter L/R (12 dB LP or BP) -> distortion L/R
//   -> effect slot L/R (8 programs, one shared reverb) -> Blend -> Master -> soft limit
// Modulation (all 0..1): room light, LFO A, LFO B, stick X, stick Y, sequencer, noise box S&H 3 and 6.
// Control values move every 16 samples; gains ramp per sample. No allocation after prepare().
#pragma once
#include "fz_params.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace fz {

constexpr int kTick = 16;
constexpr float kPi = 3.14159265358979f;
inline float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
inline float midiHz(float m) { return 440.f * std::pow(2.f, (m - 69.f) / 12.f); }
// ---- value laws (also used for the text on screen) ----
inline float expLaw(float v, float lo, float hi) { return lo * std::pow(hi / lo, clampf(v, 0, 100) / 100.f); }
inline float attSeconds(float v) { return expLaw(v, 0.002f, 20.f); }
inline float relSeconds(float v) { return expLaw(v, 0.005f, 30.f); }
inline float aattSeconds(float v) { return expLaw(v, 0.001f, 10.f); }
inline float nrateHz(float v) { return expLaw(v, 0.05f, 30.f); }
inline float lrateHz(float v) { return expLaw(v, 0.02f, 20.f); }
inline float srateHz(float v) { return expLaw(v, 0.1f, 20.f); }
inline float cutHz(float v) { return expLaw(v, 30.f, 18000.f); }
inline float glideSeconds(float v) { return v <= 0 ? 0.f : expLaw(v, 0.005f, 2.f); }
inline float npitMidi(float v) { return 12.f + clampf(v, 0, 100) * 0.88f; }         // C0 .. E7
inline int divOf(float v) { return 2 + (int)(clampf(v, 0, 100) * 0.14f + 0.5f); }   // 2 .. 16
// Tune ranges of the five saws (MIDI notes): C0-G2, B1-G3, D3-B4, E4-C6, G5-D7.
inline float tuneMidi(int saw, float v)
{
    static const float lo[5] = {12, 35, 50, 64, 79}, hi[5] = {43, 55, 71, 84, 98};
    return lo[saw] + (hi[saw] - lo[saw]) * clampf(v, 0, 100) / 100.f;
}
inline float snapMidi(float m, int mode, int root)
{
    if (mode <= 0) return m;
    static const uint16_t sets[4] = {0xfff, 0xab5, 0x5ad, 0x4a9};   // chromatic, major, natural minor, minor pentatonic
    const int set = sets[mode - 1];
    int best = (int)std::floor(m + 0.5f);
    float bd = 99.f;
    const int base = (int)std::floor(m);
    for (int n = base - 3; n <= base + 4; ++n) {
        const int pc = ((n - root) % 12 + 12) % 12;
        const float d = std::fabs((float)n - m);
        if (((set >> pc) & 1) && d < bd) { bd = d; best = n; }
    }
    return (float)best;
}

struct Rng {
    uint32_t s = 1;
    void seed(uint32_t v) { s = v ? v : 1; }
    float uni() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (float)(s >> 8) * (1.f / 16777216.f); }
    float bi() { return uni() * 2.f - 1.f; }
};

inline float blep(float t, float dt)
{
    if (t < dt) { t /= dt; return t + t - t * t - 1.f; }
    if (t > 1.f - dt) { t = (t - 1.f) / dt; return t * t + t + t + 1.f; }
    return 0.f;
}
inline float wrap01(float p) { if (p >= 1.f) p -= 1.f; else if (p < 0.f) p += 1.f; return p; }
inline float sine01(float p)   // sin(2 pi p), parabolic, error below 0.1 %
{
    float x = p * 2.f - 1.f;
    float y = 4.f * x * (1.f - std::fabs(x));
    return -(y * (0.775f + 0.225f * std::fabs(y)));
}

// ---- envelope: attack towards 1, decay to sustain, release to 0; updated once a tick ----
struct Env {
    float v = 0.f;
    int stage = 0;   // 0 idle/release, 1 attack, 2 decay/sustain
    bool was = false;
    float tick(bool gate, float ka, float kd, float sus, float kr, bool loop)
    {
        if (gate && !was) stage = 1;
        was = gate;
        if (loop) {
            if (stage == 1) { v += (1.25f - v) * ka; if (v >= 1.f) { v = 1.f; stage = 0; } }
            else { v *= kr; if (v < 0.01f && gate) stage = 1; }
        } else if (gate) {
            if (stage == 0) stage = 1;
            if (stage == 1) { v += (1.25f - v) * ka; if (v >= 1.f) { v = 1.f; stage = 2; } }
            else v = sus + (v - sus) * kd;
        } else {
            stage = 0;
            v *= kr;
        }
        if (v < 2e-5f && stage != 1) v = 0.f;
        return v;
    }
};

struct Saw { float ph = 0, gain = 0, drift = 0, dtarget = 0, midi = -1, inc = 0, last = 0, lastGain = 0; };
struct Bank { Saw saw[5]; Env env; float amp = 0; };
struct Box {
    float ph = 0, aph = 0, sq = 0, sq2 = 0, sh = 0, shs = 0, amp = 0;
    int count = 0;
    bool high = false, half = false;
    Env env;
};
struct Vco { float ph = 0, sub = 0, amp = 0, note = 60, dec[6] = {0, 0, 0, 0, 0, 0}; Env env; };

struct Svf {
    float ic1 = 0, ic2 = 0, a1 = 0, a2 = 0, a3 = 0, k = 1;
    void set(float fc, float res, float sr)
    {
        const float g = std::tan(kPi * clampf(fc, 20.f, sr * 0.44f) / sr);
        k = 2.f - 1.92f * clampf(res, 0.f, 1.f);
        a1 = 1.f / (1.f + g * (g + k));
        a2 = g * a1;
        a3 = g * a2;
    }
    void clear() { ic1 = ic2 = 0; }
};

// ---- a ring buffer of floats ----
struct Line {
    std::vector<float> d;
    int w = 0;
    void size(int n) { d.assign((size_t)n, 0.f); w = 0; }
    void clear() { std::memset(d.data(), 0, d.size() * sizeof(float)); w = 0; }
    int len() const { return (int)d.size(); }
    void push(float x) { d[(size_t)w] = x; if (++w >= len()) w = 0; }
    float tap(int back) const { int i = w - back; if (i < 0) i += len(); return d[(size_t)i]; }   // back >= 1
    float read(float back) const
    {
        const int i = (int)back;
        const float f = back - (float)i;
        return tap(i) * (1.f - f) + tap(i + 1) * f;
    }
};

// Two-head pitch shifter up one octave.
struct Octave {
    Line line;
    float ph = 0;
    void prepare(float sr) { line.size((int)(sr * 0.08f) + 8); }
    void clear() { line.clear(); ph = 0; }
    float run(float x)
    {
        line.push(x);
        const float win = (float)line.len() - 8.f;
        ph += 1.f / win;
        if (ph >= 1.f) ph -= 1.f;
        const float p2 = ph >= 0.5f ? ph - 0.5f : ph + 0.5f;
        const float g1 = 1.f - std::fabs(2.f * ph - 1.f), g2 = 1.f - std::fabs(2.f * p2 - 1.f);
        return line.read(2.f + (1.f - ph) * win) * g1 + line.read(2.f + (1.f - p2) * win) * g2;
    }
};

// One 8 line feedback delay network, stereo in and out.
struct Reverb {
    Line l[8];
    float lp[8] = {0}, g[8] = {0}, damp = 0.4f;
    int n[8] = {0};
    void prepare(float sr)
    {
        static const int base[8] = {1423, 1601, 1867, 2053, 2251, 2399, 2687, 2903};
        for (int i = 0; i < 8; ++i) { n[i] = (int)(base[i] * sr / 44100.f); l[i].size(n[i] + 4); }
    }
    void clear() { for (int i = 0; i < 8; ++i) { l[i].clear(); lp[i] = 0; } }
    void set(float size, float tone, float sr)
    {
        const float rt = 0.8f * std::pow(14.f, clampf(size, 0, 1));   // 0.8 .. 11 s
        for (int i = 0; i < 8; ++i) g[i] = std::pow(10.f, -3.f * (float)n[i] / (rt * sr));
        damp = 0.12f + 0.75f * clampf(tone, 0, 1);
    }
    void run(float inL, float inR, float& outL, float& outR)
    {
        float y[8], sum = 0;
        for (int i = 0; i < 8; ++i) {
            const float t = l[i].tap(n[i]);
            lp[i] += damp * (t - lp[i]);
            y[i] = lp[i] * g[i];
            sum += y[i];
        }
        sum *= 0.25f;
        for (int i = 0; i < 8; ++i) l[i].push((i & 1 ? inR : inL) * 0.35f + y[i] - sum);
        outL = (y[0] - y[2] + y[4] - y[6]) * 0.6f;
        outR = (y[1] - y[3] + y[5] - y[7]) * 0.6f;
    }
};

enum Prog { Shimmer, OctaveEcho, ReverseEcho, ModEcho, Ring, Crush, Phase, Resonance };

struct Slot {
    Line line;
    Octave oct;
    int cur = 0;
    float fade = 1.f, dfade = 0.f, time = 0.3f, timeGoal = 0.3f, ph = 0, ph2 = 0, hold = 0, lp = 0, ap[6] = {0}, fb = 0;
    float x = 0, y = 0, z = 0, xs = 0, ys = 0, zs = 0;
    void prepare(float sr) { line.size((int)(sr * 2.1f) + 8); oct.prepare(sr); }
    void clear() { line.clear(); oct.clear(); ph = ph2 = hold = lp = fb = 0; std::memset(ap, 0, sizeof(ap)); }
    // Returns the slot's own output; send goes to the shared reverb.
    float run(float in, float sr, float& send)
    {
        xs += 0.002f * (x - xs);
        ys += 0.002f * (y - ys);
        zs += 0.002f * (z - zs);
        send = 0;
        float out = 0;
        switch (cur) {
        case Shimmer: send = in; break;
        case OctaveEcho: {
            glide(sr);
            const float d = line.read(time * sr);
            const float up = oct.run(d);
            lp += 0.5f * (d * 0.55f + up * 0.45f - lp);
            line.push(in + lp * xs * 0.9f);
            out = d;
            send = d * zs;
            break;
        }
        case ReverseEcho: {
            const float win = clampf(timeGoal, 0.08f, 1.0f) * sr;
            if (ph <= 0.f || ph >= 1.f) ph = 0.f;
            time += 0.001f * (win - time);
            const float w = time > 16.f ? time : win;
            ph += 1.f / w;
            if (ph >= 1.f) ph -= 1.f;
            const float p2 = ph >= 0.5f ? ph - 0.5f : ph + 0.5f;
            const float g1 = 1.f - std::fabs(2.f * ph - 1.f), g2 = 1.f - std::fabs(2.f * p2 - 1.f);
            const float d = line.read(2.f + ph * w * 2.f) * g1 + line.read(2.f + p2 * w * 2.f) * g2;
            line.push(in + d * xs * 0.85f);
            out = d;
            send = d * zs;
            break;
        }
        case ModEcho: {
            glide(sr);
            ph += 0.6f / sr;
            if (ph >= 1.f) ph -= 1.f;
            const float d = line.read(time * sr + (1.f + sine01(ph)) * zs * 0.004f * sr + 1.f);
            lp += 0.45f * (d - lp);
            line.push(in + lp * xs * 0.92f);
            out = d;
            send = d * 0.15f;
            break;
        }
        case Ring: {
            ph2 += (0.05f + ys * ys * 12.f) / sr;
            if (ph2 >= 1.f) ph2 -= 1.f;
            const float f = 20.f * std::pow(150.f, xs) * (1.f + 0.25f * sine01(ph2) * ys);
            ph += f / sr;
            if (ph >= 1.f) ph -= 1.f;
            out = in * sine01(ph) * 1.4f;
            send = out * zs;
            break;
        }
        case Crush: {
            ph += (1000.f * std::pow(30.f, 1.f - xs)) / sr;
            if (ph >= 1.f) { ph -= std::floor(ph); const float q = std::pow(2.f, 14.f - ys * 11.f); hold = std::floor(in * q + 0.5f) / q; }
            lp += (0.05f + 0.95f * zs) * (hold - lp);
            out = lp;
            break;
        }
        case Phase: {
            ph += (0.03f + ys * ys * 6.f) / sr;
            if (ph >= 1.f) ph -= 1.f;
            const float m = 0.5f + 0.5f * sine01(ph) * xs;
            const float c = -0.95f + 1.55f * m * m;
            float s = in + fb * zs * 0.85f;
            for (int i = 0; i < 6; ++i) { const float o = -c * s + ap[i]; ap[i] = s + c * o; s = o; }
            fb = clampf(s, -2.f, 2.f);
            out = (in + s) * 0.56f;
            break;
        }
        default: {   // Resonance: a tuned comb into the reverb
            time += 0.0006f * (timeGoal - time);
            const float d = line.read(clampf(time * sr, 2.f, (float)line.len() - 4.f));
            lp += 0.6f * (d - lp);
            line.push(clampf(in * (1.f - 0.6f * xs) + lp * (0.5f + 0.48f * xs), -2.f, 2.f));
            out = d * 1.35f;
            send = d * zs;
            break;
        }
        }
        return out;
    }
    // the delay time moves slowly enough to bend, never to jump
    void glide(float sr) { time += clampf(0.0002f * (timeGoal - time), -0.5f / sr, 0.5f / sr); }
    void targets()
    {
        switch (cur) {
        case OctaveEcho: case ModEcho: timeGoal = 0.04f * std::pow(37.f, y); break;          // 40 ms .. 1.5 s
        case ReverseEcho: timeGoal = 0.08f * std::pow(12.f, y); break;                       // 80 ms .. 1 s
        case Resonance: timeGoal = 1.f / (40.f * std::pow(25.f, y)); break;                  // 40 Hz .. 1 kHz
        default: break;
        }
    }
};

class Engine {
public:
    float target[kNumParams];
    float bpm = 120.f;
    bool transportPlaying = false;
    double ppq = 0.0;
    // Set when the engine itself moved a parameter (pad latch, Stop): the plugin reports these to the host.
    bool changed[kNumParams];
    bool anyChanged = false;

    Engine()
    {
        for (int i = 0; i < kNumParams; ++i) { target[i] = kParams[i].def; changed[i] = false; prev_[i] = target[i]; }
    }
    void prepare(double sampleRate)
    {
        sr_ = (float)sampleRate;
        for (int s = 0; s < 2; ++s) slot_[s].prepare(sr_);
        rev_.prepare(sr_);
        slotShim_.prepare(sr_);
        reset();
    }
    void reset()
    {
        awake_ = false;
        dirty_ = false;
        killing_ = 0;
        since_ = 0;
        tickPos_ = 0;
        padMask_ = latchMask_ = 0;
        nKeys_ = 0;
        clearSound();
        for (int i = 0; i < kNumParams; ++i) prev_[i] = target[i];
    }
    bool awake() const { return awake_; }

    void noteOn(int note, float vel)
    {
        const bool wasAwake = awake_;
        wake();
        vel_ = 0.6f + 0.4f * vel;
        if (note >= 36 && note <= 41) {
            const int v = note - 36;
            const int hp = holdParam(v);
            if (target[p_latch] > 0.5f) {
                const bool held = target[hp] > 0.5f;
                if (held && !wasAwake) return;          // the first press only wakes what the program holds
                move(hp, held ? 0.f : 1.f);
                if (held) latchMask_ &= ~(1 << v); else latchMask_ |= 1 << v;
            } else
                padMask_ |= 1 << v;
            return;
        }
        for (int i = 0; i < nKeys_; ++i)
            if (keys_[i] == note) return;
        if (nKeys_ == 16) { std::memmove(keys_, keys_ + 1, 15 * sizeof(int)); --nKeys_; }
        keys_[nKeys_++] = note;
    }
    void noteOff(int note)
    {
        if (note >= 36 && note <= 41) { padMask_ &= ~(1 << (note - 36)); return; }
        for (int i = 0; i < nKeys_; ++i)
            if (keys_[i] == note) {
                std::memmove(keys_ + i, keys_ + i + 1, (size_t)(nKeys_ - i - 1) * sizeof(int));
                --nKeys_;
                break;
            }
    }
    // All-notes-off and the STOP key: fade out in 30 ms, then forget every tail. The next key starts again.
    void stop()
    {
        for (int v = 0; v < 6; ++v)
            if (latchMask_ & (1 << v)) move(holdParam(v), 0.f);
        latchMask_ = padMask_ = 0;
        nKeys_ = 0;
        if (awake_) killing_ = (int)(sr_ * 0.03f);
    }
    // The twelve plate keys on the screen: momentary.
    void plate(int k, bool down)
    {
        const int note = 2000 + k;
        if (down) noteOn(note, 0.8f); else noteOff(note);
    }

    void process(float* outL, float* outR, int n)
    {
        for (int i = 0; i < n; ++i) {
            if (tickPos_ == 0) tick();
            const int room = kTick - tickPos_;
            const int m = n - i < room ? n - i : room;
            if (awake_) render(outL + i, outR + i, m);
            else { std::memset(outL + i, 0, (size_t)m * sizeof(float)); std::memset(outR + i, 0, (size_t)m * sizeof(float)); }
            tickPos_ = (tickPos_ + m) % kTick;
            i += m - 1;
        }
        if (transportPlaying) ppq += (double)n * bpm / 60.0 / sr_;
    }

    // ---- read by tests and by the plugin ----
    float source(int i) const { return src_[i]; }
    float bankEnv(int b) const { return bank_[b].env.v; }
    float boxEnv(int b) const { return box_[b].env.v; }
    float vcoEnv(int v) const { return vco_[v].env.v; }
    float sawHz(int b, int s) const { return bank_[b].saw[s].inc * sr_; }
    float vcoMidi(int v) const { return vco_[v].note; }
    int seqStep() const { return step_; }

    static int holdParam(int v)   // voice 1..6 -> its Hold
    {
        static const int h[6] = {p_hold1, p_hold2, p_nhold3, p_hold4, p_hold5, p_nhold6};
        return h[v];
    }

private:
    void move(int i, float v)
    {
        target[i] = v;
        prev_[i] = v;
        changed[i] = true;
        anyChanged = true;
    }
    void wake()
    {
        if (killing_ > 0) { killing_ = 0; clearSound(); }
        if (!awake_) {
            if (dirty_) clearSound();
            awake_ = true;
            dirty_ = true;
            tickPos_ = 0;
        }
    }
    void clearSound()
    {
        rng_.seed(0x5eed1234u);
        for (int b = 0; b < 4; ++b) {
            bank_[b] = Bank();
            for (int s = 0; s < 5; ++s) bank_[b].saw[s].ph = 0.05f * (float)s;
        }
        for (int b = 0; b < 2; ++b) box_[b] = Box();
        for (int v = 0; v < 2; ++v) { vco_[v] = Vco(); }
        for (int s = 0; s < 2; ++s) { slot_[s].clear(); slot_[s].fade = 1.f; slot_[s].dfade = 0; slot_[s].cur = (int)target[s ? p_pgr : p_pgl]; slot_[s].x = -1; }
        rev_.clear();
        slotShim_.clear();
        shim_ = shimGain_ = revOutL_ = revOutR_ = 0;
        for (int c = 0; c < 8; ++c) gl_[c] = gr_[c] = dgl_[c] = dgr_[c] = 0;
        for (int i = 0; i < 2; ++i) { flt_[i].clear(); }
        lfoPh_[0] = lfoPh_[1] = 0;
        lfoSm_[0] = lfoSm_[1] = 0.5f;
        room_ = roomGoal_ = 0.5f;
        roomCount_ = 0;
        seqPos_ = 0;
        step_ = 0;
        seqVal_ = 0;
        noteCount_ = 0;
        master_ = -1;
        cutSm_[0] = cutSm_[1] = -1;
        std::memset(src_, 0, sizeof(src_));
    }

    void tick()
    {
        // a single Hold switched on by hand (a disc on the screen) also wakes it
        if (!awake_) {
            int diffs = 0, holds = 0;
            for (int i = 0; i < kNumParams; ++i)
                if (target[i] != prev_[i]) ++diffs;
            for (int v = 0; v < 6; ++v) {
                const int h = holdParam(v);
                if (target[h] > 0.5f && prev_[h] <= 0.5f) ++holds;
            }
            if (since_ > (int)(sr_ * 1.5f) / kTick && diffs == 1 && holds == 1) wake();
        }
        for (int i = 0; i < kNumParams; ++i) prev_[i] = target[i];
        ++since_;
        if (!awake_) return;

        const float dt = (float)kTick / sr_;
        auto coef = [dt](float seconds) { return 1.f - std::exp(-dt / (seconds > 0.0005f ? seconds : 0.0005f)); };

        // ---- sources ----
        if (--roomCount_ <= 0) { roomCount_ = (int)(1.3f / dt); roomGoal_ = rng_.uni(); }
        room_ += (roomGoal_ - room_) * coef(0.7f);
        src_[0] = room_;
        for (int k = 0; k < 2; ++k) {
            const int base = k ? p_lwavb : p_lwava;
            static const float mul[3] = {1, 6, 10};
            lfoPh_[k] += lrateHz(target[base + 1]) * mul[(int)target[base + 2]] * dt;
            lfoPh_[k] -= std::floor(lfoPh_[k]);
            const float sq = lfoPh_[k] < 0.5f ? 1.f : 0.f;
            const float tri = 1.f - std::fabs(lfoPh_[k] * 2.f - 1.f);
            const float w = target[base] * 0.01f;
            lfoSm_[k] += (sq + (tri - sq) * w - lfoSm_[k]) * coef(0.002f);
            src_[1 + k] = lfoSm_[k];
        }
        src_[3] = target[p_stkx] * 0.01f;
        src_[4] = target[p_stky] * 0.01f;
        // sequencer
        const int stages = 3 + (int)target[p_stages];
        const int sync = (int)target[p_ssync];
        float frac;
        if (sync > 0 && transportPlaying) {
            static const double div[6] = {1, 2, 1, 0.5, 1.0 / 3.0, 0.25};
            const double pos = ppq / div[sync] + 1e-6;
            const double fl = std::floor(pos);
            step_ = (int)(((long long)fl % stages + stages) % stages);
            frac = (float)(pos - fl);
        } else {
            static const float div[6] = {1, 2, 1, 0.5f, 1.f / 3.f, 0.25f};
            const float hz = sync > 0 ? bpm / 60.f / div[sync] : srateHz(target[p_srate]);
            seqPos_ += hz * dt;
            while (seqPos_ >= (float)stages) seqPos_ -= (float)stages;
            step_ = (int)seqPos_;
            if (step_ >= stages) step_ = 0;
            frac = seqPos_ - (float)step_;
        }
        seqVal_ += (target[p_s1 + step_] * 0.01f - seqVal_) * coef(0.004f);
        src_[5] = seqVal_;
        const bool seqGate = target[p_g1 + step_] > 0.5f && frac < 0.5f;
        const int seqTo = (int)target[p_seqto];   // 0 none, 1-4 drones, 5-6 noise, 7 A, 8 B, 9 all drones
        src_[6] = box_[0].shs;
        src_[7] = box_[1].shs;

        const int snap = (int)target[p_snap], root = (int)target[p_root];
        const float drift = target[p_drift] * 0.01f;

        // ---- drone banks ----
        static const int voiceOfBank[4] = {0, 1, 3, 4};
        for (int b = 0; b < 4; ++b) {
            Bank& k = bank_[b];
            const int base = p_md1_1 + b * (p_md2_1 - p_md1_1);
            const int pVolt = base + 10, pAtt = base + 11, pRel = base + 12, pHold = base + 13, pLamt = base + 14, pSrc = base + 15;
            const bool gate = target[pHold] > 0.5f || (padMask_ & (1 << voiceOfBank[b])) || (seqGate && (seqTo == b + 1 || seqTo == 9));
            const float before = k.env.v;
            k.env.tick(gate, coef(attSeconds(target[pAtt]) * 0.6f), 1.f, 1.f, 1.f - coef(relSeconds(target[pRel]) * 0.22f), false);
            k.amp = before;
            if (k.env.v <= 0.f && before <= 0.f) { for (int s = 0; s < 5; ++s) k.saw[s].midi = -1; continue; }
            const float volt = target[pVolt] * 0.01f;
            fmd_[b] = volt > 0.5f ? (volt - 0.5f) * 1.5f : 0.f;   // at most 0.75: the step stays positive
            const float light = target[pLamt] * 0.01f * src_[(int)target[pSrc]];
            for (int s = 0; s < 5; ++s) {
                Saw& w = k.saw[s];
                const int mode = (int)target[base + s];
                if (rng_.uni() < dt * 1.5f) w.dtarget = rng_.bi();
                w.drift += (w.dtarget - w.drift) * coef(0.8f);
                float m = snapMidi(tuneMidi(s, target[base + 5 + s]), snap, root) - volt * 24.f + w.drift * drift * 0.25f;
                if (mode == 2) m += light * 12.f;
                if (w.midi < 0) w.midi = m; else w.midi += (m - w.midi) * coef(0.012f);
                w.inc = clampf(midiHz(w.midi) / sr_, 0.f, 0.45f);
                w.lastGain = w.gain;
                w.gain += ((mode > 0 ? 1.f : 0.f) - w.gain) * coef(0.006f);
                if (mode == 0 && w.gain < 1e-4f) w.gain = 0;
            }
        }
        // ---- noise boxes ----
        for (int b = 0; b < 2; ++b) {
            Box& x = box_[b];
            const int base = b ? p_nrate6 : p_nrate3;
            const bool gate = target[base + 11] > 0.5f || (padMask_ & (1 << (b ? 5 : 2))) || (seqGate && seqTo == 5 + b);
            const float before = x.env.v;
            x.env.tick(gate, coef(attSeconds(target[base + 9]) * 0.6f), 1.f, 1.f, 1.f - coef(relSeconds(target[base + 10]) * 0.22f), false);
            x.amp = before;
        }
        // ---- oscillators ----
        int low = -1, high = -1;
        for (int i = 0; i < nKeys_; ++i) {
            const float m = keyMidi(keys_[i]);
            if (low < 0 || m < keyMidi(keys_[low])) low = i;
            if (high < 0 || m > keyMidi(keys_[high])) high = i;
        }
        const float glide = glideSeconds(target[p_glide]);
        for (int v = 0; v < 2; ++v) {
            Vco& o = vco_[v];
            const int base = v ? p_waveb : p_wavea;
            const bool hold = target[base + 10] > 0.5f, loop = target[base + 11] > 0.5f;
            const bool gate = hold || nKeys_ > 0 || (seqGate && seqTo == 7 + v);
            if (nKeys_ > 0) {
                const float goal = keyMidi(keys_[v ? high : low]);
                if (glide <= 0 || noteCount_ == 0) o.note = goal;
                else o.note += (goal - o.note) * coef(glide * 0.35f);
            }
            const float before = o.env.v;
            if ((gate || loop) && before <= 0.f && o.amp <= 0.f) { o.ph = o.sub = 0.f; }
            o.env.tick(gate || loop, coef(aattSeconds(target[base + 6]) * 0.6f), 1.f - coef(relSeconds(target[base + 7]) * 0.22f),
                       target[base + 8] * 0.01f, 1.f - coef(relSeconds(target[base + 9]) * 0.22f), loop);
            o.amp = before;
            const float m = o.note + ((float)target[base + 1] - 2.f) * 12.f + target[base + 2];
            oinc_[v] = clampf(midiHz(m) / sr_, 0.f, 0.4f);
            float w = target[base + 4] * 0.01f + target[base + 5] * 0.0045f * (src_[2] * 2.f - 1.f);
            const float edge = clampf(oinc_[v], 0.02f, 0.3f);
            wid_[v] = clampf(w, edge, 1.f - edge);
        }
        if (nKeys_ > 0) noteCount_ = 1;

        // ---- mixer ----
        for (int c = 0; c < 8; ++c) {
            const float lv = target[p_lvl_d1 + 2 * c] * 0.01f, pan = target[p_pan_d1 + 2 * c] * 0.01f;
            const float a = (pan + 1.f) * 0.25f * kPi, g = lv * lv;
            const float nl = g * std::cos(a), nr = g * std::sin(a);
            if (master_ < 0) { gl_[c] = nl; gr_[c] = nr; }
            dgl_[c] = (nl - gl_[c]) / kTick;
            dgr_[c] = (nr - gr_[c]) / kTick;
        }
        // ---- filters ----
        const bool link = target[p_link] > 0.5f;
        for (int s = 0; s < 2; ++s) {
            const int base = s ? p_frqr : p_frql;
            const int mb = (s && link) ? p_frql : base;
            const float v = target[base] + target[mb + 3] * src_[(int)target[mb + 4]] * 0.6f;
            if (cutSm_[s] < 0) cutSm_[s] = v; else cutSm_[s] += (v - cutSm_[s]) * coef(0.006f);
            if (master_ < 0) resSm_[s] = target[base + 1] * 0.01f;
            else resSm_[s] += (target[base + 1] * 0.01f - resSm_[s]) * coef(0.01f);
            flt_[s].set(cutHz(cutSm_[s]), resSm_[s], sr_);
            const float bp = target[base + 2] > 0.5f ? 1.f : 0.f;
            if (master_ < 0) bpMix_[s] = bp; else bpMix_[s] += (bp - bpMix_[s]) * coef(0.01f);
        }
        // ---- effects ----
        for (int s = 0; s < 2; ++s) {
            Slot& f = slot_[s];
            const int want = (int)target[s ? p_pgr : p_pgl];
            const float ramp = 1.f / (0.02f * sr_);
            if (want != f.cur) {
                f.dfade = -ramp;
                if (f.fade <= 0.f) { f.clear(); f.cur = want; f.x = -1; f.dfade = ramp; }
            } else
                f.dfade = ramp;
            float xyz[3];
            for (int a = 0; a < 3; ++a)
                xyz[a] = clampf(target[p_fxx + a] * 0.01f + target[p_xamt + a] * 0.01f * src_[(int)target[p_xsrc + a]], 0.f, 1.f);
            const bool fresh = f.x < 0;
            f.x = xyz[0];
            f.y = xyz[1];
            f.z = xyz[2];
            f.targets();
            if (fresh) { f.xs = f.x; f.ys = f.y; f.zs = f.z; f.time = f.cur == ReverseEcho ? f.timeGoal * sr_ : f.timeGoal; }
        }
        const bool shim = slot_[0].cur == Shimmer || slot_[1].cur == Shimmer;
        const Slot& sh = slot_[0].cur == Shimmer ? slot_[0] : slot_[1];
        rev_.set(shim ? sh.ys : 0.55f, shim ? sh.zs : 0.5f, sr_);
        shimGain_ += ((shim ? sh.xs * 0.42f : 0.f) - shimGain_) * coef(0.05f);

        // ---- distortion, blend, master ----
        const float dist = target[p_dist] * 0.01f, drive = 1.f + target[p_gain] * 0.3f;
        const float bl = target[p_blend] * 0.01f;
        const float vol = target[p_vol] * 0.01f;
        if (master_ < 0) { dist_ = dist; drive_ = drive; blend_ = bl; master_ = 0.f; dm_ = vol * vol * 2.8f / 64.f; }
        dist_ += (dist - dist_) * coef(0.01f);
        drive_ += (drive - drive_) * coef(0.01f);
        blend_ += (bl - blend_) * coef(0.01f);
        dry_ = std::cos(blend_ * 1.35f);
        wet_ = std::sin(blend_ * 1.45f);
        const float ref = drive_ * 0.3f;
        norm_ = 0.3f / (ref / std::sqrt(1.f + ref * ref));
        // master: a 3 ms ramp; the first one after waking starts from silence
        dm_ = (vol * vol * 2.8f - master_) / (kTick * 8.f);
    }

    float keyMidi(int note) const
    {
        const bool free = target[p_plates] > 0.5f;
        int n = note;
        if (note >= 2000) n = 60 + (note - 2000);          // screen plates: C3 upwards
        else if (note >= 42 && note <= 51) n = 60 + note - 42;   // pads 7-16: plates 1-10
        if (!free) return (float)n;
        const int pc = ((n % 12) + 12) % 12;
        return (float)n + target[p_pt1 + pc];
    }

    void render(float* outL, float* outR, int n)
    {
        float ch[8][kTick];
        std::memset(ch, 0, sizeof(ch));
        const float step = 1.f / kTick;
        // drones
        static const int chanOfBank[4] = {0, 1, 5, 6};
        for (int b = 0; b < 4; ++b) {
            Bank& k = bank_[b];
            if (k.amp <= 0.f && k.env.v <= 0.f) continue;
            float* out = ch[chanOfBank[b]];
            const float d = fmd_[b];
            float fb[kTick];
            for (int i = 0; i < n; ++i) fb[i] = 0;
            for (int s = 0; s < 5; ++s) {
                Saw& w = k.saw[s];
                if (w.gain <= 0.f && w.lastGain <= 0.f) continue;
                const Saw& o = k.saw[(s + 4) % 5];
                float ph = w.ph, last = w.last, other = o.last;
                float g = w.lastGain + (w.gain - w.lastGain) * (float)tickPos_ * step;
                const float dg = (w.gain - w.lastGain) * step;
                for (int i = 0; i < n; ++i) {
                    float inc = w.inc;
                    if (d > 0.f) inc *= 1.f + d * other;   // past half Volt the saws push each other
                    ph += inc;
                    if (ph >= 1.f) ph -= 1.f;
                    float y = 2.f * ph - 1.f - blep(ph, inc);
                    y += 0.16f * (y * y - 0.3333f);
                    last = y > 1.f ? 1.f : (y < -1.f ? -1.f : y);
                    fb[i] += last * g;
                    g += dg;
                }
                w.ph = ph;
                w.last = last;
            }
            float a = k.amp + (k.env.v - k.amp) * (float)tickPos_ * step;
            const float da = (k.env.v - k.amp) * step;
            for (int i = 0; i < n; ++i) { out[i] = fb[i] * a * 0.24f; a += da; }
        }
        // noise boxes
        for (int b = 0; b < 2; ++b) {
            Box& x = box_[b];
            const int base = b ? p_nrate6 : p_nrate3;
            const float mr = nrateHz(target[base]) * (target[base + 1] > 0.5f ? 10.f : 1.f) / sr_;
            const float dep = target[base + 2] * 0.01f;
            const int div = divOf(target[base + 3]);
            const float pit = target[base + 4];
            const bool hi = target[base + 5] > 0.5f, fm = target[base + 7] > 0.5f, am = target[base + 8] > 0.5f;
            const float noise = target[base + 6] * 0.01f;
            const float abase = midiHz(npitMidi(pit) - (hi ? 0.f : 36.f)) / sr_;
            const float tone = pit <= 0.f ? 0.f : 1.f;
            float finc = abase;
            if (fm) finc *= std::pow(2.f, dep * (x.sq * 24.f + x.sq2 * 12.f) / 12.f);
            finc = clampf(finc, 0.f, 0.4f);
            const bool open = x.amp > 0.f || x.env.v > 0.f;
            float a = x.amp + (x.env.v - x.amp) * (float)tickPos_ * step;
            const float da = (x.env.v - x.amp) * step;
            float* out = ch[b ? 7 : 2];
            const float k1 = 1.f - std::exp(-1.f / (0.0012f * sr_));
            for (int i = 0; i < n; ++i) {
                x.ph += mr;
                if (x.ph >= 1.f) x.ph -= 1.f;
                const bool high = x.ph < 0.5f;
                if (high && !x.high) {
                    x.sh = rng_.uni();
                    if (++x.count >= div) { x.count = 0; x.half = !x.half; }
                }
                x.high = high;
                x.sq += k1 * ((high ? 1.f : 0.f) - x.sq);
                x.sq2 += k1 * ((x.half ? 1.f : 0.f) - x.sq2);
                x.shs += k1 * 0.4f * (x.sh - x.shs);
                if (!open) continue;
                x.aph += finc;
                if (x.aph >= 1.f) x.aph -= 1.f;
                float y = (x.aph < 0.5f ? 1.f : -1.f) + blep(x.aph, finc) - blep(wrap01(x.aph + 0.5f), finc);
                y = y * tone * (1.f - 0.6f * noise) + rng_.bi() * noise * 1.3f;
                const float amp = am ? 1.f - dep * (1.f - x.sq) : 1.f;
                out[i] = y * amp * a * 0.32f;
                a += da;
            }
        }
        // oscillators, at twice the rate, then a 7 tap half band
        const float fm = target[p_fm] * 0.01f * 1.5f;
        const bool openA = vco_[0].amp > 0.f || vco_[0].env.v > 0.f, openB = vco_[1].amp > 0.f || vco_[1].env.v > 0.f;
        if (openA || openB) {
            float a[2], da[2];
            for (int v = 0; v < 2; ++v) {
                da[v] = (vco_[v].env.v - vco_[v].amp) * step;
                a[v] = vco_[v].amp + da[v] * (float)tickPos_;
            }
            const int wa = (int)target[p_wavea], wb = (int)target[p_waveb];
            const float subA = target[p_suba] * 0.01f, subB = target[p_subb] * 0.01f;
            for (int i = 0; i < n; ++i) {
                float two[2][2];
                for (int h = 0; h < 2; ++h) {
                    float raw = 0;
                    two[0][h] = osc(vco_[0], wa, oinc_[0] * 0.5f, wid_[0], subA, raw);
                    float incB = oinc_[1] * 0.5f;
                    if (fm > 0.f) incB = clampf(incB * (1.f + fm * raw), -0.45f, 0.45f);
                    float unused;
                    two[1][h] = osc(vco_[1], wb, incB, wid_[1], subB, unused);
                }
                for (int v = 0; v < 2; ++v) {
                    float* z = vco_[v].dec;   // z[0..5] older samples
                    const float x6 = two[v][0], x7 = two[v][1];
                    const float y = 0.5f * z[3] + 0.28125f * (z[2] + z[4]) - 0.03125f * (z[0] + x6);
                    z[0] = z[2]; z[1] = z[3]; z[2] = z[4]; z[3] = z[5]; z[4] = x6; z[5] = x7;
                    ch[3 + v][i] = y * a[v] * 0.55f * vel_;
                    a[v] += da[v];
                }
            }
        }
        // mix, filters, distortion, effects, master
        const float shimG = shimGain_;
        for (int i = 0; i < n; ++i) {
            float l = 0, r = 0;
            for (int c = 0; c < 8; ++c) {
                l += ch[c][i] * gl_[c];
                r += ch[c][i] * gr_[c];
                gl_[c] += dgl_[c];
                gr_[c] += dgr_[c];
            }
            float s[2] = {l, r};
            float send[2] = {0, 0}, own[2];
            for (int k = 0; k < 2; ++k) {
                Svf& f = flt_[k];
                const float v3 = s[k] - f.ic2, v1 = f.a1 * f.ic1 + f.a2 * v3, v2 = f.ic2 + f.a2 * f.ic1 + f.a3 * v3;
                f.ic1 = clampf(2.f * v1 - f.ic1, -3.f, 3.f);
                f.ic1 -= f.ic1 * f.ic1 * f.ic1 * (1.f / 27.f);
                f.ic2 = clampf(2.f * v2 - f.ic2, -6.f, 6.f);
                float y = v2 + (v1 * std::sqrt(f.k) * 1.2f - v2) * bpMix_[k];
                const float g = y * drive_;
                y += dist_ * (g / std::sqrt(1.f + g * g) * norm_ - y);
                s[k] = y;
                Slot& fx = slot_[k];
                fx.fade = clampf(fx.fade + fx.dfade, 0.f, 1.f);
                own[k] = fx.run(y * fx.fade, sr_, send[k]) * fx.fade;
                send[k] *= fx.fade;
            }
            if (shimG > 1e-4f) shim_ = shimOct_(revOutL_ + revOutR_);
            else shim_ = 0;
            const float sh = clampf(shim_ * shimG, -1.f, 1.f);
            rev_.run(send[0] + sh, send[1] + sh, revOutL_, revOutR_);
            float mix[2] = {s[0] * dry_ + (own[0] + revOutL_) * wet_, s[1] * dry_ + (own[1] + revOutR_) * wet_};
            master_ += dm_;
            float gain = master_;
            if (killing_ > 0) gain *= (float)killing_ / (sr_ * 0.03f);
            for (int k = 0; k < 2; ++k) {
                float y = mix[k] * gain;
                const float m = std::fabs(y);
                if (m > 0.64f) { const float e = (m - 0.64f) / 0.25f; y = std::copysign(0.64f + 0.25f * e / (1.f + e), y); }   // never past 0.89
                (k ? outR : outL)[i] = y;
            }
            if (killing_ > 0 && --killing_ == 0) {
                awake_ = false;
                dirty_ = false;
                clearSound();
                for (int j = i + 1; j < n; ++j) outL[j] = outR[j] = 0;
                return;
            }
        }
    }

    // Every wave's fundamental is in step with the sine, and a closed oscillator starts at phase 0: A and B in unison
    // add up instead of cancelling (saw against pulse used to lose most of its fundamental).
    float osc(Vco& o, int wave, float inc, float w, float sub, float& raw)
    {
        const float ainc = std::fabs(inc) + 1e-9f;
        const float before = o.ph;
        o.ph = wrap01(o.ph + inc);
        const float p = o.ph;
        if (inc > 0 && p < before) o.sub = o.sub > 0.5f ? 0.f : 1.f;
        float y;
        switch (wave) {
        case 0: y = sine01(p); break;
        case 1: y = 1.f - 4.f * std::fabs(wrap01(p + 0.25f) - 0.5f); break;
        case 2: y = 1.f - 2.f * p + blep(p, ainc); break;
        case 3: y = (p < w ? 1.f : -1.f) + blep(p, ainc) - blep(wrap01(p + 1.f - w), ainc) - (2.f * w - 1.f); break;
        case 4: { const float q = wrap01(p + 0.5f * w); y = q < w ? -1.f + 2.f * q / w : 1.f - 2.f * (q - w) / (1.f - w); break; }
        default: { const float s = sine01(p), t = 1.f - 4.f * std::fabs(wrap01(p + 0.25f) - 0.5f); y = s + (t - s) * w; break; }
        }
        raw = y;
        if (sub > 0.f) {
            const float sp = o.sub * 0.5f + p * 0.5f;   // half rate phase
            y += sub * 0.8f * ((sp < 0.5f ? 1.f : -1.f) + blep(sp, ainc * 0.5f) - blep(wrap01(sp + 0.5f), ainc * 0.5f));
        }
        return y;
    }
    float shimOct_(float x) { return slotShim_.run(x * 0.5f); }

    float sr_ = 44100.f;
    bool awake_ = false, dirty_ = false;
    int killing_ = 0, since_ = 0, tickPos_ = 0, padMask_ = 0, latchMask_ = 0, nKeys_ = 0, keys_[16] = {0}, noteCount_ = 0;
    float prev_[kNumParams];
    float vel_ = 0.9f;
    Rng rng_;
    Bank bank_[4];
    Box box_[2];
    Vco vco_[2];
    float fmd_[4] = {0}, oinc_[2] = {0}, wid_[2] = {0.5f, 0.5f};
    float gl_[8] = {0}, gr_[8] = {0}, dgl_[8] = {0}, dgr_[8] = {0};
    Svf flt_[2];
    float cutSm_[2] = {-1, -1}, resSm_[2] = {0, 0}, bpMix_[2] = {0, 0};
    Slot slot_[2];
    Reverb rev_;
    Octave slotShim_;
    float shim_ = 0, shimGain_ = 0, revOutL_ = 0, revOutR_ = 0;
    float lfoPh_[2] = {0, 0}, lfoSm_[2] = {0.5f, 0.5f}, room_ = 0.5f, roomGoal_ = 0.5f, seqPos_ = 0, seqVal_ = 0;
    int roomCount_ = 0, step_ = 0;
    float src_[8] = {0};
    float dist_ = 0, drive_ = 1, blend_ = 0, dry_ = 1, wet_ = 0, norm_ = 1, master_ = -1, dm_ = 0;
};

} // namespace fz
