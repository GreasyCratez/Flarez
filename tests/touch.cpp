// Screen plates and joystick, through the plugin itself: python tests/touch.py
#define GC_PLUGIN_ENTRY(x)
#include "../src/Flarez.cpp"
#include <cstdio>

static int fails = 0;
static void check(bool ok, const char* what) { std::printf("%s %s\n", ok ? "ok  " : "FAIL", what); if (!ok) ++fails; }

int main()
{
    Flarez p;
    p.prepare(44100, 128);
    float l[128], r[128];
    float* out[2] = {l, r};
    auto run = [&](float seconds) {
        float peak = 0;
        for (int i = 0; i < (int)(seconds * 44100 / 128); ++i) {
            mpc::ProcessContext ctx;
            ctx.outputs = out;
            ctx.numFrames = 128;
            ctx.sampleRate = 44100;
            p.process(ctx);
            for (float v : l) peak = std::max(peak, std::fabs(v));
        }
        return peak;
    };
    const int pl = p_plate1 + 4;

    p.set(pl, 1);                       // latch on (default): tap
    check(run(2) > 0.01f && p.get(pl) > 0.5f, "latch on: a tap sounds and stays, plate stays lit");
    p.set(pl, 0);                       // tap again
    run(8);
    check(run(0.5f) < 0.001f, "latch on: second tap lets go");

    p.set(p_latch, 0);
    p.set(pl, 1);                       // one tap, nothing else from the MPC
    const float first = run(0.2f);
    check(first > 0.01f && p.get(pl) < 0.5f, "latch off: a tap sounds and the plate unlights by itself");
    run(8);
    check(run(0.5f) < 0.001f, "latch off: the note ends by itself");
    p.set(pl, 1);
    check(run(0.2f) > 0.01f, "latch off: the next tap sounds again");
    run(8);

    p.set(p_latch, 1);
    p.set(pl, 1);
    run(1);
    p.set(p_stop, 1);
    run(0.5f);
    check(p.get(pl) < 0.5f && run(0.5f) == 0, "STOP releases a latched plate and unlights it");

    p.set(pl, 1);
    run(1);
    p.reset();
    check(run(1) > 0.01f && p.get(pl) > 0.5f, "after a reset a lit plate sounds again, never lit and silent");
    p.set(pl, 0);
    run(1);

    p.set(p_stkx, 80); p.set(p_stky, 20);
    run(0.1f);
    check(p.get(p_stkx) == 80 && p.get(p_stky) == 20, "stick holds while touched");
    p.set(p_stkx, 0);                   // the MPC's lift: one axis, then the other
    run(0.01f);
    p.set(p_stky, 0);
    run(0.1f);
    check(std::fabs(p.get(p_stkx) - 50) < 0.001f && std::fabs(p.get(p_stky) - 50) < 0.001f, "lift: stick returns to centre");
    p.set(p_stkx, 0); p.set(p_stky, 70);
    run(0.1f);
    check(p.get(p_stkx) == 0 && p.get(p_stky) == 70, "left edge is still a position, not a lift");

    std::printf("FAILS: %d\n", fails);
    return fails;
}
