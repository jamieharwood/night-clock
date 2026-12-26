CXX ?= g++
CXXFLAGS ?= -std=gnu++17 -Wall -Wextra -O2 -I lib/nightclock_core/include
CORE_SRC := $(wildcard lib/nightclock_core/src/*.cpp)
TEST_SRC := test/test_native/test_main.cpp

.PHONY: test
test: native_tests
	./native_tests

native_tests: $(CORE_SRC) $(TEST_SRC)
	$(CXX) $(CXXFLAGS) -o $@ $(CORE_SRC) $(TEST_SRC)
