/* main.c - temporary test driver. */
#include <stdio.h>
#include "wset.h"

int main(void)
{
    Process p = { .id = 1, .len = 7, .refs = {1, 2, 1, 3, 2, 2, 4} };
    printf("WSS at t=5, delta=3: %d (expected 2)\n", wset_size(&p, 5, 3));
    return 0;
}
