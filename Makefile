CXXFLAGS = -O3 -g0
LDFLAGS = $(CXXFLAGS)

dnsseed: dns.o bitcoin.o netbase.o protocol.o db.o main.o util.o explorer.o
	g++ -pthread $(LDFLAGS) -o dnsseed dns.o bitcoin.o netbase.o protocol.o db.o main.o util.o explorer.o -lcrypto -lcurl -lconfig++

%.o: %.cpp *.h
	g++ -std=c++11 -pthread $(CXXFLAGS) -Wall -Wno-unused -Wno-sign-compare -Wno-reorder -Wno-comment -c -o $@ $<

.PHONY: test
test: dnsseed tests/seed_policy_tests
	./tests/seed_policy_tests
	python3 -m unittest discover -s tests -v

tests/seed_policy_tests: tests/seed_policy_tests.cpp db.o netbase.o protocol.o util.o explorer.o
	g++ -std=c++11 -pthread $(CXXFLAGS) -I. -o $@ $^ $(LDFLAGS) -lcrypto -lcurl
