/* mkobserver.c - creates the Observer immortal in the CircleMUD player file.
 * Standalone: no CircleMUD headers needed. Struct layout matches structs.h
 * with MAX_NAME_LENGTH=20, EXDSCR_LENGTH=240, MAX_TITLE_LENGTH=80,
 * MAX_PWD_LENGTH=10, HOST_LENGTH=30, MAX_TONGUE=3, MAX_SKILLS=200, MAX_AFFECT=32.
 * Must be compiled on the same arch (64-bit) as circle to match sizeof(). */

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <ctype.h>
#include <unistd.h>
#include <crypt.h>

/* ---- type aliases matching structs.h ---- */
typedef signed char      sbyte;
typedef unsigned char    ubyte;
typedef signed short int sh_int;
typedef unsigned char    byte;
typedef unsigned long    bitvector_t;
typedef sh_int           room_vnum;

/* ---- nested structs (must match structs.h exactly) ---- */
struct char_special_data_saved {
    int         alignment;
    long        idnum;
    long        act;
    long        affected_by;
    sh_int      apply_saving_throw[5];
};

struct player_special_data_saved {
    byte    skills[201];
    byte    PADDING0;
    byte    talks[3];
    int     wimp_level;
    byte    freeze_level;
    sh_int  invis_level;
    room_vnum load_room;
    long    pref;
    ubyte   bad_pws;
    sbyte   conditions[3];
    ubyte   spare0, spare1, spare2, spare3, spare4, spare5;
    int     spells_to_learn;
    int     spare7, spare8, spare9, spare10, spare11, spare12, spare13;
    int     spare14, spare15, spare16;
    long    spare17, spare18, spare19, spare20, spare21;
};

struct char_ability_data {
    sbyte str, str_add, intel, wis, dex, con, cha;
};

struct char_point_data {
    sh_int  mana, max_mana;
    sh_int  hit,  max_hit;
    sh_int  move, max_move;
    sh_int  armor;
    int     gold, bank_gold, exp;
    sbyte   hitroll, damroll;
};

struct affected_type {
    sh_int  type, duration;
    sbyte   modifier;
    byte    location;
    long    bitvector;
    struct affected_type *next;
};

struct char_file_u {
    char    name[21];
    char    description[240];
    char    title[81];
    byte    sex, chclass, level;
    sh_int  hometown;
    time_t  birth;
    int     played;
    ubyte   weight, height;
    char    pwd[11];
    struct char_special_data_saved  char_specials_saved;
    struct player_special_data_saved player_specials_saved;
    struct char_ability_data         abilities;
    struct char_point_data           points;
    struct affected_type             affected[32];
    time_t  last_logon;
    char    host[31];
};

#define OBSERVER_NAME     "Observer"
#define OBSERVER_PASSWORD "mudwatcher"
#define OBSERVER_LEVEL    34

static int str_eq(const char *s, const char *t)
{
    while (*s && *t)
        if (tolower((unsigned char)*s++) != tolower((unsigned char)*t++)) return 0;
    return *s == 0 && *t == 0;
}

int main(int argc, char **argv)
{
    const char *player_file = (argc > 1) ? argv[1] : "lib/etc/players";
    FILE *fl;
    struct char_file_u buf;
    long max_idnum = 0;

    fl = fopen(player_file, "r+");
    if (!fl) fl = fopen(player_file, "w+");
    if (!fl) { perror(player_file); return 1; }

    while (fread(&buf, sizeof(buf), 1, fl) == 1) {
        if (buf.char_specials_saved.idnum > max_idnum)
            max_idnum = buf.char_specials_saved.idnum;
        if (str_eq(OBSERVER_NAME, buf.name)) {
            printf("Observer already exists (level %d).\n", buf.level);
            fclose(fl);
            return 0;
        }
    }

    memset(&buf, 0, sizeof(buf));
    strncpy(buf.name, OBSERVER_NAME, 20);
    buf.sex     = 1;
    buf.chclass = 0;
    buf.level   = OBSERVER_LEVEL;
    buf.birth   = time(NULL);
    buf.weight  = 150;
    buf.height  = 72;
    buf.char_specials_saved.idnum = max_idnum + 1;
    buf.points.max_hit  = buf.points.hit  = 500;
    buf.points.max_mana = buf.points.mana = 500;
    buf.points.max_move = buf.points.move = 500;
    buf.player_specials_saved.pref = 128; /* PRF_AUTOEXIT (1<<7) */
    strncpy(buf.pwd, OBSERVER_PASSWORD, 10);

    fseek(fl, 0L, SEEK_END);
    if (fwrite(&buf, sizeof(buf), 1, fl) != 1) {
        perror("fwrite"); fclose(fl); return 1;
    }

    printf("Observer immortal created (level %d, idnum %ld).\n",
           OBSERVER_LEVEL, max_idnum + 1);
    fclose(fl);
    return 0;
}
