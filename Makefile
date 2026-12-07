CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Wpedantic -O2 -MMD -MP
CPPFLAGS ?= -Iinclude -Idata_structures/include
BUILD := build
SOURCES := src/util.c src/timer.c src/reader.c src/index_file.c src/cli.c src/query.c src/fetch.c src/index_app.c src/search_app.c src/app.c src/main.c data_structures/src/item.c data_structures/src/offset_set.c data_structures/src/abb.c data_structures/src/avl.c data_structures/src/rubro_negra.c data_structures/src/tree.c
OBJECTS := $(patsubst %.c,$(BUILD)/%.o,$(SOURCES))
TREE_OBJECTS := $(BUILD)/src/util.o $(BUILD)/data_structures/src/item.o $(BUILD)/data_structures/src/abb.o $(BUILD)/data_structures/src/avl.o $(BUILD)/data_structures/src/rubro_negra.o $(BUILD)/data_structures/src/tree.o
TEST_OBJECTS := $(TREE_OBJECTS) $(BUILD)/data_structures/src/offset_set.o
ASAN_CFLAGS ?= -std=c99 -Wall -Wextra -Wpedantic -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all clean
all: trabalho

.PHONY: test asan asan-test
test: trabalho $(BUILD)/test_roundtrip
	./tests/run_tests.sh

asan: trabalho_asan

asan-test: trabalho_asan $(BUILD)/test_roundtrip_asan
	ASAN_OPTIONS=detect_leaks=1 BINARY=./trabalho_asan ROUNDTRIP=./$(BUILD)/test_roundtrip_asan SKIP_VALGRIND=1 ./tests/run_tests.sh

trabalho: $(OBJECTS)
	$(CC) $(CFLAGS) $(OBJECTS) -o $@

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/%.o: %.c | $(BUILD)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(BUILD)/test_roundtrip: tests/test_roundtrip.c $(TEST_OBJECTS) | $(BUILD)
	$(CC) $(CPPFLAGS) $(CFLAGS) $^ -o $@

$(BUILD)/test_roundtrip_asan: tests/test_roundtrip.c src/util.c data_structures/src/item.c data_structures/src/offset_set.c data_structures/src/abb.c data_structures/src/avl.c data_structures/src/rubro_negra.c data_structures/src/tree.c
	$(CC) $(CPPFLAGS) $(ASAN_CFLAGS) $^ -o $@

trabalho_asan: $(SOURCES) $(wildcard include/*.h data_structures/include/*.h)
	$(CC) $(CPPFLAGS) $(ASAN_CFLAGS) $(SOURCES) -o $@

clean:
	rm -rf $(BUILD) trabalho trabalho_asan

-include $(OBJECTS:.o=.d)
