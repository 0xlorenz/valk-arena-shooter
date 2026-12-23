VALK ?= valk
GLSLC ?= glslc
SHADER_DIR := shaders
SPV_DIR := assets/shaders

VERT_SRCS := $(wildcard $(SHADER_DIR)/*.vert)
FRAG_SRCS := $(wildcard $(SHADER_DIR)/*.frag)
COMP_SRCS := $(wildcard $(SHADER_DIR)/*.comp)
SPV_OUTS := \
	$(patsubst $(SHADER_DIR)/%.vert,$(SPV_DIR)/%.vert.spv,$(VERT_SRCS)) \
	$(patsubst $(SHADER_DIR)/%.frag,$(SPV_DIR)/%.frag.spv,$(FRAG_SRCS)) \
	$(patsubst $(SHADER_DIR)/%.comp,$(SPV_DIR)/%.comp.spv,$(COMP_SRCS))

.PHONY: all shaders build release run test lint clean

all: shaders build

shaders: $(SPV_OUTS)

$(SPV_DIR):
	@mkdir -p $(SPV_DIR)

$(SPV_DIR)/%.vert.spv: $(SHADER_DIR)/%.vert | $(SPV_DIR)
	$(GLSLC) --target-env=vulkan1.1 -O $< -o $@

$(SPV_DIR)/%.frag.spv: $(SHADER_DIR)/%.frag $(SHADER_DIR)/common.glsl | $(SPV_DIR)
	$(GLSLC) --target-env=vulkan1.1 -O $< -o $@

$(SPV_DIR)/%.comp.spv: $(SHADER_DIR)/%.comp | $(SPV_DIR)
	$(GLSLC) --target-env=vulkan1.1 -O $< -o $@

build: shaders
	$(VALK) build ./src -o ./valk-arena-shooter --release-fast

release: shaders
	$(VALK) build ./src --release -o ./valk-arena-shooter

run: build
	./valk-arena-shooter

# The long bot matches run side by side with everything else
test: shaders
	@mkdir -p debug
	$(VALK) build ./src --test --opt -o ./debug/tests
	$(VALK) build ./src --test --opt --filter "match:" -o ./debug/matches
	@rm -f debug/run-none.exit debug/run-0.exit debug/run-1.exit debug/run-2.exit
	@for m in none 0 1 2; do \
		bin=matches; [ $$m = none ] && bin=tests; \
		(MATCH=$$m ./debug/$$bin > debug/run-$$m.log 2>&1; echo $$? > debug/run-$$m.exit) & \
	done; wait; \
	for m in 0 1 2 none; do grep -vE "OK$$|^-+$$|^$$" debug/run-$$m.log; done; \
	[ "$$(cat debug/run-none.exit debug/run-0.exit debug/run-1.exit debug/run-2.exit | sort -u)" = 0 ] && echo "> All tests passed"

lint:
	$(VALK) check ./src --deny-warnings

clean:
	rm -rf ./valk-arena-shooter ./debug $(SPV_DIR)
