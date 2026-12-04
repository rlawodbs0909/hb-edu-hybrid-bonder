# host build + unit test (any PC with gcc)
CC      ?= gcc
CFLAGS  ?= -O2 -std=c11 -Wall -Wextra -Werror
BUILD   := build

# target build (STM32H743, needs arm-none-eabi-gcc and your board's startup/HAL files in ./bsp)
TCC     := arm-none-eabi-gcc
TFLAGS  := -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -O2 -ffunction-sections -fdata-sections -Wall

.PHONY: all test target clean
all: $(BUILD)/test_fw

$(BUILD)/test_fw: src/hbedu_fw.c src/hbedu_fw.h test/test_fw.c | $(BUILD)
	$(CC) $(CFLAGS) -o $@ src/hbedu_fw.c test/test_fw.c -lm

test: $(BUILD)/test_fw
	./$(BUILD)/test_fw

target: | $(BUILD)
	$(TCC) $(TFLAGS) -c src/hbedu_fw.c -o $(BUILD)/hbedu_fw.o
	@echo "object built; link with bsp/ startup + HAL to produce hbedu_fw.elf/.hex"

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
