* Innkeeper wine teleport trigger
* Fires when the buy message for wine appears in the room
* Attach to innkeeper mob (vnum 3002) via OLC: mtrigedit, type MOB_ACT (16)
#30000
innkeeper wine trigger~
16 100 bottle of wine~
%send% %actor% The innkeeper gives you a knowing look. The floor lurches beneath you.
%echoaround% %actor% %actor.name% vanishes through the floor with a startled yelp.
%teleport% %actor% 3200
%send% %actor% You land heavily on cold stone steps in the dark.
~
$
