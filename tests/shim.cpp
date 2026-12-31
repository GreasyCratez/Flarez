// C interface to the engine, for the tests (ctypes).
#include "../src/fz_engine.h"
#include "mpc_plugin.h"
#define X extern "C" __declspec(dllexport)
X void* fz_new(double sr) { auto* e = new fz::Engine(); e->prepare(sr); return e; }
X void fz_del(void* e) { delete (fz::Engine*)e; }
X void fz_set(void* e, int i, float v) { ((fz::Engine*)e)->target[i] = v; }
X float fz_get(void* e, int i) { return ((fz::Engine*)e)->target[i]; }
X void fz_program(void* e, int k) { auto* g = (fz::Engine*)e; for (int i = 0; i < kNumParams; ++i) g->target[i] = kPrograms[k][i]; }
X void fz_reset(void* e) { ((fz::Engine*)e)->reset(); }
X void fz_on(void* e, int n, float v) { ((fz::Engine*)e)->noteOn(n, v); }
X void fz_off(void* e, int n) { ((fz::Engine*)e)->noteOff(n); }
X void fz_stop(void* e) { ((fz::Engine*)e)->stop(); }
X void fz_plate(void* e, int k, int d) { ((fz::Engine*)e)->plate(k, d != 0); }
X void fz_clock(void* e, float bpm, int playing, double ppq) { auto* g = (fz::Engine*)e; g->bpm = bpm; g->transportPlaying = playing != 0; if (ppq >= 0) g->ppq = ppq; }
X void fz_run(void* e, float* l, float* r, int n) { mpc::ScopedDenormalsOff off; ((fz::Engine*)e)->process(l, r, n); }
X float fz_peek(void* e, int what, int a, int b)
{
    auto* g = (fz::Engine*)e;
    switch (what) {
    case 0: return g->awake() ? 1.f : 0.f;
    case 1: return g->source(a);
    case 2: return g->bankEnv(a);
    case 3: return g->boxEnv(a);
    case 4: return g->vcoEnv(a);
    case 5: return g->sawHz(a, b);
    case 6: return g->vcoMidi(a);
    default: return (float)g->seqStep();
    }
}
