/*
 * wset.h - interface of the Thrashing / Working-Set simulator.
 *
 * Idea (Silberschatz, Operating System Concepts, Virtual Memory chapter):
 *  - The working set WS(t, delta) of a process is the set of distinct pages
 *    referenced in its last `delta` references.
 *  - D = sum of all working-set sizes. If D > m (available frames),
 *    the system is thrashing.
 */
#ifndef WSET_H
#define WSET_H

#define MAX_PROCS 8
#define MAX_REFS  1024

/* One process and its page reference string. */
typedef struct {
    int id;
    int len;               /* number of references */
    int refs[MAX_REFS];    /* page numbers */
} Process;

/* Simulation settings and all processes. */
typedef struct {
    int delta;             /* working-set window size */
    int frames;            /* m: total available frames */
    int nprocs;
    Process procs[MAX_PROCS];
} Config;

/* Result at one point in time t. */
typedef struct {
    int t;
    int wss[MAX_PROCS];    /* working-set size of each process at time t */
    int demand;            /* D = sum of wss */
    int thrashing;         /* 1 if D > frames, else 0 */
} Snapshot;

/* wset.c: core logic (to be written by the student). */
int wset_size(const Process *p, int t, int delta);
void wset_snapshot(const Config *cfg, int t, Snapshot *out);

#endif /* WSET_H */
