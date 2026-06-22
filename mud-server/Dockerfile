FROM debian:bookworm-slim AS builder

# PULSE_VIOLENCE controls real-world combat round length (default 2s).
# Increase for slower combat — gives LLM more time to react per round.
ARG PULSE_VIOLENCE_SECS=6

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc make git libcrypt-dev ca-certificates libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 https://github.com/Khorlane/CircleMUD .

# Patch combat pulse: PULSE_VIOLENCE = N RL_SEC where RL_SEC = *PULSE_PER_SECOND
RUN sed -i "s/#define PULSE_VIOLENCE.*/#define PULSE_VIOLENCE (${PULSE_VIOLENCE_SECS} RL_SEC)/" src/structs.h

# 5-minute idle-to-void gives LLM plenty of time between cycles
RUN sed -i 's/^int idle_void =.*/int idle_void = 300;/' src/config.c

# Set mortal start room to our town square
RUN sed -i 's/mortal_start_room = [0-9]*/mortal_start_room = 3000/' src/config.c

# Patch: innkeeper cellar spec proc — intercept "buy wine/bottle" and teleport to room 3200
COPY src_patch/innkeeper.c /tmp/innkeeper.c
RUN cat /tmp/innkeeper.c >> src/spec_procs.c && \
    awk '/^void assign_mobiles\(void\);$/{print "SPECIAL(innkeeper_cellar);"; print; next} \
         /^void assign_mobiles\(void\)$/{in_f=1} \
         in_f && /^\}/{print "  ASSIGNMOB(3002, innkeeper_cellar);"; in_f=0} \
         {print}' \
        src/spec_assign.c > /tmp/sa.c && mv /tmp/sa.c src/spec_assign.c

RUN mkdir -p bin && touch src/.accepted && make -C src ../bin/circle

# Build the mkobserver utility (standalone, no CircleMUD headers)
COPY src_patch/mkobserver.c /tmp/mkobserver.c
RUN gcc -o /src/bin/mkobserver /tmp/mkobserver.c -lcrypt


FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libcrypt1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /mud
COPY --from=builder /src/bin/circle ./bin/circle
COPY --from=builder /src/bin/mkobserver ./bin/mkobserver
COPY --from=builder /src/lib/ ./lib/
COPY world/ ./lib/world/

EXPOSE 4000
CMD ["sh", "-c", "mkdir -p lib/etc && ./bin/mkobserver lib/etc/players && ./bin/circle -q 4000"]
