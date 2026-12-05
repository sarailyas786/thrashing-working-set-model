/* wset.c - core working-set logic. */
#include "wset.h"

/*
 * wset_size - number of DISTINCT pages in the last `delta` references of
 * process p, ending at index t (inclusive).
 */
int wset_size(const Process *p, int t, int delta)
{
    /* Window start: delta references back, but never before index 0. */
    int start = t - delta + 1;
    if (start < 0) {
        start = 0;
    }

    int count = 0;
    for (int i = start; i <= t; i++) {
        /* Count refs[i] only if the same page did not appear earlier
         * inside the window (so every page is counted once). */
        int seen_before = 0;
        for (int j = start; j < i; j++) {
            if (p->refs[j] == p->refs[i]) {
                seen_before = 1;
            }
        }
        if (!seen_before) {
            count++;
        }
    }
    return count;
}

/*
 * wset_snapshot - fill `out` with the working-set sizes of all processes
 * at time t, the total demand D and whether the system is thrashing.
 * A process whose reference string is shorter than t+1 has already
 * finished, so it demands 0 frames.
 */
void wset_snapshot(const Config *cfg, int t, Snapshot *out)
{
    out->t = t;
    out->demand = 0;

    for (int i = 0; i < cfg->nprocs; i++) {
        if (t < cfg->procs[i].len) {
            out->wss[i] = wset_size(&cfg->procs[i], t, cfg->delta);
        } else {
            out->wss[i] = 0;
        }
        out->demand += out->wss[i];
    }

    /* Thrashing when total demand D exceeds the available frames m. */
    out->thrashing = (out->demand > cfg->frames) ? 1 : 0;
}
