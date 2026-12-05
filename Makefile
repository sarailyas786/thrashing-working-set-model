# Thrashing and the Working-Set Model - build with: make
# Needs only gcc and make. No root access required.

.RECIPEPREFIX = >

TOPIC   ?= 12
CC      ?= gcc
CFLAGS  ?= -std=c11 -Wall -Wextra -Wpedantic -Werror -O2 -g
CPPFLAGS = -Iinclude
BUILD   = build
BIN     = $(BUILD)/wset
SRC     = $(wildcard src/*.c)
OBJ     = $(SRC:src/%.c=$(BUILD)/%.o)

.PHONY: all run test clean package

all: $(BIN)

$(BIN): $(OBJ)
> $(CC) $(CFLAGS) $^ -o $@

$(BUILD)/%.o: src/%.c $(wildcard include/*.h) | $(BUILD)
> $(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(BUILD):
> mkdir -p $(BUILD)

run: $(BIN)
> ./$(BIN)

test: $(BIN)
> sh tests/run_tests.sh

package:
> git archive --format=zip --prefix=Topic$(TOPIC)_Code/ -o Topic$(TOPIC)_Code.zip HEAD
> @echo "Created Topic$(TOPIC)_Code.zip"

clean:
> rm -rf $(BUILD)
