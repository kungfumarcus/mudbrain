
SPECIAL(innkeeper_cellar)
{
  if (!IS_NPC(ch) && CMD_IS("buy")) {
    if (strstr(argument, "wine") || strstr(argument, "bottle")) {
      act("$n gives you a long, knowing look and nods once toward the floor.", FALSE, (struct char_data *) me, 0, ch, TO_VICT);
      act("$n gives $N a knowing nod toward the floor.", FALSE, (struct char_data *) me, 0, ch, TO_NOTVICT);
      char_from_room(ch);
      char_to_room(ch, real_room(3200));
      act("$n drops through a trapdoor in the ceiling.", FALSE, ch, 0, 0, TO_ROOM);
      send_to_char(ch, "The floor drops out from under you.\r\nYou land hard on cold stone steps in the dark.\r\n");
      do_look(ch, "", 0, 0);
      return 1;
    }
  }
  return 0;
}
