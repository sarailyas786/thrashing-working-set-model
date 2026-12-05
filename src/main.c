/* main.c - temporary test driver. */
#include <stdio.h>
#include "wset.h"

int main(void)
{
    Config cfg = { .delta = 4, .frames = 5, .nprocs = 2 };
    cfg.procs[0] = (Process){ .id = 1, .len = 8, .refs = {1, 2, 3, 4, 5, 1, 2, 3} };
    cfg.procs[1] = (Process){ .id = 2, .len = 8, .refs = {7, 7, 7, 8, 7, 7, 8, 7} };

    printf("delta=%d frames=%d\n", cfg.delta, cfg.frames);
    for (int t = 0; t < 8; t++) {
        Snapshot s;
        wset_snapshot(&cfg, t, &s);
        printf("t=%d  P1=%d P2=%d  D=%d  %s\n", t, s.wss[0], s.wss[1],
               s.demand, s.thrashing ? "THRASHING" : "ok");
    }
    return 0;
}
