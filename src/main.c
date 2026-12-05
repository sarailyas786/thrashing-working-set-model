/* main.c - command line entry point.
 * Usage: wset [--csv] INPUT_FILE
 * Reads delta, frames and the processes' reference strings from INPUT_FILE
 * and prints, for every time step t, each process's working-set size, the
 * total demand D and whether the system is thrashing (D > frames). */
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#include "wset.h"

/* fail - print an error with the line number, close the file, return -1.
 * One helper keeps every error message in the same format. */
static int fail(FILE *f, const char *path, int lineno, const char *msg)
{
    fprintf(stderr, "Error in '%s' line %d: %s\n", path, lineno, msg);
    fclose(f);
    return -1;
}

/* parse_process - read "<id> <page> <page> ..." from text p into pr.
 * Returns NULL on success or an error message. Rejects non-numeric text,
 * negative pages, empty strings and strings longer than MAX_REFS. */
static const char *parse_process(const char *p, Process *pr)
{
    int used = 0;
    int page = 0;

    if (sscanf(p, "%d%n", &pr->id, &used) != 1) {
        return "process needs a numeric id";
    }
    p += used;
    pr->len = 0;
    while (sscanf(p, "%d%n", &page, &used) == 1) {
        if (page < 0) {
            return "page numbers cannot be negative";
        }
        if (pr->len >= MAX_REFS) {
            return "reference string is too long";
        }
        pr->refs[pr->len++] = page;
        p += used;
    }
    while (isspace((unsigned char)*p)) {
        p++;
    }
    if (*p != '\0') {
        return "reference string must contain only numbers";
    }
    if (pr->len == 0) {
        return "process has no page references";
    }
    return NULL;
}

/* load_config - read the whole input file into cfg.
 * Returns 0 on success, -1 on any error (message already printed). */
static int load_config(const char *path, Config *cfg)
{
    FILE *f = fopen(path, "r");
    if (f == NULL) {
        fprintf(stderr, "Error: cannot open '%s'\n", path);
        return -1;
    }
    memset(cfg, 0, sizeof *cfg);

    char line[8192];
    int lineno = 0;
    while (fgets(line, sizeof line, f) != NULL) {
        lineno++;
        char word[32];
        int used = 0;
        if (sscanf(line, "%31s%n", word, &used) != 1 || word[0] == '#') {
            continue; /* blank line or comment */
        }
        const char *rest = line + used;

        if (strcmp(word, "delta") == 0) {
            if (sscanf(rest, "%d", &cfg->delta) != 1 || cfg->delta < 1) {
                return fail(f, path, lineno, "delta must be a number >= 1");
            }
        } else if (strcmp(word, "frames") == 0) {
            if (sscanf(rest, "%d", &cfg->frames) != 1 || cfg->frames < 1) {
                return fail(f, path, lineno, "frames must be a number >= 1");
            }
        } else if (strcmp(word, "process") == 0) {
            if (cfg->nprocs >= MAX_PROCS) {
                return fail(f, path, lineno, "too many processes");
            }
            const char *err = parse_process(rest, &cfg->procs[cfg->nprocs]);
            if (err != NULL) {
                return fail(f, path, lineno, err);
            }
            cfg->nprocs++;
        } else {
            return fail(f, path, lineno, "unknown keyword");
        }
    }
    fclose(f);

    if (cfg->delta < 1 || cfg->frames < 1 || cfg->nprocs < 1) {
        fprintf(stderr, "Error: file needs delta, frames and at least one process\n");
        return -1;
    }
    return 0;
}

/* print_results - one line per time step, as a table or as CSV. */
static void print_results(const Config *cfg, int csv)
{
    int steps = 0;
    for (int i = 0; i < cfg->nprocs; i++) {
        if (cfg->procs[i].len > steps) {
            steps = cfg->procs[i].len;
        }
    }

    if (csv) {
        printf("t");
        for (int i = 0; i < cfg->nprocs; i++) {
            printf(",P%d", cfg->procs[i].id);
        }
        printf(",D,frames,thrashing\n");
    } else {
        printf("delta=%d frames=%d\n", cfg->delta, cfg->frames);
    }

    for (int t = 0; t < steps; t++) {
        Snapshot s;
        wset_snapshot(cfg, t, &s);
        if (csv) {
            printf("%d", t);
            for (int i = 0; i < cfg->nprocs; i++) {
                printf(",%d", s.wss[i]);
            }
            printf(",%d,%d,%d\n", s.demand, cfg->frames, s.thrashing);
        } else {
            printf("t=%-3d", t);
            for (int i = 0; i < cfg->nprocs; i++) {
                printf(" P%d=%d", cfg->procs[i].id, s.wss[i]);
            }
            printf("  D=%d  %s\n", s.demand, s.thrashing ? "THRASHING" : "ok");
        }
    }
}

int main(int argc, char **argv)
{
    int csv = 0;
    const char *path = NULL;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--csv") == 0) {
            csv = 1;
        } else if (path == NULL) {
            path = argv[i];
        } else {
            path = NULL;
            break;
        }
    }
    if (path == NULL) {
        fprintf(stderr, "Usage: %s [--csv] INPUT_FILE\n", argv[0]);
        return 2;
    }

    Config cfg;
    if (load_config(path, &cfg) != 0) {
        return 1;
    }
    print_results(&cfg, csv);
    return 0;
}
