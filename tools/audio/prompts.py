import json,sys
COMMON="No vocals, no singing, no spoken words."
C={
"music1":[
 ("m-street",150,"Instrumental, 78 BPM, D minor, steady tempo throughout, starts straight on the beat. Humid late-night downtempo groove: slow dusty brushed breakbeat, deep round sub bass, worn warm electric piano chords, and a lone Chinese hammered dulcimer (yangqin) playing short hesitant repeated-note phrases that answer the chords. Faint vinyl and tape hiss, an occasional low cello swell. Patient, watchful, slightly dangerous, beautiful. No big climax, consistent energy so it can loop. "+COMMON),
 ("m-run",90,"Instrumental, 78 BPM with a double-time feel, D minor, steady tempo, starts straight on the beat. Tense night-street momentum: tight dry breakbeat, plucked upright bass ostinato, low hand drums, sharp staccato hammered dulcimer (yangqin) ostinato, low strings pushing underneath, metal percussion made of clanging shutters and pipes. Urgent but controlled, consistent energy so it can loop. "+COMMON),
],
"music2":[
 ("m-hush",120,"Instrumental, very sparse, 78 BPM implied pulse, D minor. Nocturnal and private: soft sub drone, bowed erhu harmonics far away in a tiled corridor, single plucked guzheng notes with long decays, a slow heartbeat-like muffled kick, warm tape noise. Lots of space. Suspicious, tender. Consistent so it can loop. "+COMMON),
 ("m-out",80,"Instrumental, slow, 60 BPM, D minor. A city switching its lights off one by one: solo felt piano, very sparse, each phrase shorter than the last, a lone erhu line far behind it, a low electrical hum that gradually thins. Elegiac, restrained, not sentimental. Ends almost in silence. "+COMMON),
],
"music3":[
 ("m-on",130,"Instrumental, 78 BPM, D minor turning to F major, steady tempo. Every light in the street comes back on at once: opens immediately with a full warm chord, deep sub bass, wide strings, a big slow breakbeat, ringing hammered dulcimer (yangqin) arpeggios and a soaring erhu melody, bright bells. Euphoric but nocturnal, rain-soaked, wide. Holds its energy for 90 seconds then settles into a gentle glowing electric piano and dulcimer outro. "+COMMON),
 ("a-karaoke",30,"Heard through a thick wall and a closed door from the street: a muffled instrumental karaoke backing track, slow sentimental synth-and-drum-machine ballad, mostly bass and dull mid frequencies, room reverb. Original melody. "+COMMON),
],
"amb1":[
 ("a-rain",40,"Field recording, stereo, steady heavy tropical rain at night in a narrow city street between tall buildings, rain on asphalt, on metal awnings and on plastic sheeting, gutters running. Constant level start to end, no thunder, no vehicles. No music. "+COMMON),
 ("a-city",40,"Field recording, stereo, night-time dense Asian city from street level: distant double-decker buses, minibuses changing gear, taxis on wet road, air-conditioner compressors humming overhead, faint indistinct crowd murmur far away with no intelligible words. Constant level start to end. No music, no horns close by."),
 ("a-cafe",30,"Field recording inside an old small Hong Kong cafe late at night: ceiling fan, thick china cups and saucers, a spoon stirring milk tea in a glass, a kitchen extractor and a wok in the back, fridge hum. Constant level start to end. No music, no intelligible voices."),
 ("a-mahjong",30,"Heard from the street below through an open upstairs window: mahjong tiles being shuffled and washed on a table, clattering, then tiles clicking down one after another. Slight outdoor echo. No music, no voices."),
],
"amb2":[
 ("a-umbrella",30,"Very close perspective, underneath a taut nylon umbrella in heavy rain: fat drops drumming on fabric right above the listener's head, drips off the edge, the street muffled beyond. Constant level start to end. No music, no voices."),
 ("a-clocks",30,"Close perspective inside a small watch and clock shop at night: dozens of clocks and watches ticking at slightly different rates, different pitches, wood and brass and plastic. Dry, intimate. Constant level start to end. No chimes, no music, no voices."),
 ("a-laundry",30,"Inside a small dry cleaning and laundry shop: large drum machine turning with a low rumble, regular soft thuds, a steam press hissing every few seconds, warm fluorescent hum. Constant level. No music, no voices."),
 ("a-sewing",24,"An old industrial sewing machine in a tailor's workroom, sewing in short bursts with pauses, treadle and motor whirr, thread snap, scissors on cloth twice. Close, dry. No music, no voices."),
],
"fx1":[
 ("f-tram",10,"An old double-deck electric street tram passes very close from left to right in heavy rain at night: the foot-gong bell rings a quick double ding-ding at two seconds, steel wheels grinding and rumbling on rails, overhead wire hiss and crackle, loudest at five seconds, spray of water, then receding. No music, no voices."),
 ("f-push",4,"One single powerful invisible shove of air: a very fast deep whoosh sucking in for a quarter of a second then a heavy low pressure thump that hits the chest, with a short wobbling air tail. Begins immediately. No music, no voices."),
 ("f-pushsoft",3,"One short soft invisible nudge of air, a quick low breathy whump with a little wobble, dry. Begins immediately. No music, no voices."),
 ("f-boxes",5,"A stack of full cardboard moving boxes topples over onto wet pavement, four or five heavy dull thuds and scrapes in quick succession, one box bursting with small household objects. Close, outdoors, dry. Begins immediately. No music, no voices."),
 ("f-box1",2,"One single heavy cardboard box dropped onto wet concrete, dull thud, short. Begins immediately. No music, no voices."),
 ("f-stool",2.5,"One plastic stool knocked over and rattling on wet concrete, light hollow clatter, short. Begins immediately. No music, no voices."),
],
"fx2":[
 ("f-glass",3.5,"One glass bottle shattering violently in place, bright burst, shards scattering and tinkling across wet pavement. Begins immediately. No music, no voices."),
 ("f-glassbig",5,"A whole row of glass bottles and a neon sign tube bursting in a fast chain from left to right, an electrical pop, then a long rain of small shards on wet pavement. Begins immediately. No music, no voices."),
 ("f-shriek",8,"An unnatural sustained supersonic shriek, not human: like a wet finger on the rim of a wine glass amplified until it hurts, rising in pitch for three seconds then holding, with beating overtones, windows buzzing in their frames. Begins immediately and holds constant to the end. No music, no words."),
 ("f-pen",8,"Extreme close-up of a ballpoint pen drawing fast and urgently on a sheet of paper on a hard table: quick strokes, hatching, short pauses under a tenth of a second, continuous for the entire clip. Dry, intimate. No music, no voices."),
 ("f-door",6,"From inside a quiet cafe, a heavy aluminium framed glass door is pushed open: push bar clunk, a small brass bell jingles above it, the rubber seal gives way, and the roar of heavy rain and a night street rushes in and stays. Begins immediately. No music, no voices."),
 ("f-umbrella",2.5,"One automatic umbrella snapping open right next to the listener: button click, spring, taut nylon whump, a shake of water drops. Begins immediately. No music, no voices."),
],
"fx3":[
 ("f-squeak",5,"A fingertip wiping and writing on a wet, steamed-up window pane: soft squeaks and rubbing strokes, continuous for the entire clip. Close, dry. No music, no voices."),
 ("f-steam",4,"One long burst from an industrial steam press: hydraulic clamp, a big hiss of steam blooming outward and fading. Begins immediately. No music, no voices."),
 ("f-coins",3,"A handful of coins swept across a metal counter tray and a mechanical exchange-rate board flipping its tiles over. Begins immediately. No music, no voices."),
 ("f-neon-on",4,"One large old neon sign being switched on: heavy relay clunk, transformer hum swelling, three quick stuttering electric flickers, then a steady warm buzz. Begins immediately. No music, no voices."),
 ("f-neon-off",3,"One large old neon sign being switched off for the last time: heavy relay clunk, the transformer hum dying downward in pitch, a faint tick of cooling glass. Begins immediately. No music, no voices."),
 ("f-thought",5,"A thought being placed in someone's head: a soft reversed inhaling swell, airy, glassy, close to both ears, that closes with a tiny intimate click at four seconds. Magical, unsettling, quiet. No music, no words."),
 ("f-crowd",5,"About a dozen pedestrians on a wet pavement in the rain all closing their umbrellas at slightly different moments: a scatter of clicks, folding nylon, water shaken off, shuffling wet footsteps. No music, no voices."),
],
"fx4":[
 ("f-bell",3,"One old electric street tram foot-gong, struck exactly twice in quick succession by the driver's foot: a bright round metallic ding-ding, two strikes a quarter of a second apart, then the bell metal rings out and decays naturally to silence. Close, outdoors, completely alone, no other sound at all. Begins immediately. No music, no voices."),
 ("f-tram2",10,"An old double-deck electric street tram rolls past the listener on a wet street in rain: starts far away and quiet, steel wheels rumbling and grinding on rails steadily nearer and louder, passes very close at four seconds with heavy low rumble, rattling wooden body and spray, then recedes steadily quieter until it is almost gone at ten seconds. One smooth approach, one peak, one long fade away. No bell, no music, no voices."),
 ("f-dooropen",2.5,"One aluminium framed glass shop door being pushed open by hand: a metal push bar clunk, the latch gives, a rubber seal peels away, the hinge closer sighs. Close, dry, short, single action. Begins immediately. No bell, no rain, no music, no voices."),
 ("f-doorbell",2.5,"One small brass shop bell on a spring above a door, jingling brightly four or five times as the door opens, then ringing out to silence. Close, dry, completely alone. Begins immediately. No door sound, no music, no voices."),
],
"fx5":[
 ("f-neon-on2",4,"One large old neon sign flickering on: three short separate electric stutters, zzt, zzt, zzt, each with a tick of glass and a gap of silence between them, then at one and a half seconds the tube catches and holds a loud steady warm electrical buzz until the end. Begins immediately with the first stutter. No music, no voices."),
 ("f-squeak2",6,"Loud, close, continuous squeaking of a wet fingertip rubbing back and forth on clean wet glass, high rubbery squeaks with no pauses at all for the entire clip. Dry. Begins immediately. No music, no voices."),
 ("f-pen1",1,"One single short fast ballpoint pen stroke scratched across a sheet of paper on a hard table, extreme close-up, dry, crisp. Only one stroke, then silence. Begins immediately. No music, no voices."),
 ("f-pen2",1,"Two very quick ballpoint pen strokes back and forth on a sheet of paper on a hard table, a zigzag scribble, extreme close-up, dry. Begins immediately. No music, no voices."),
 ("f-pen3",1,"One long curved ballpoint pen stroke on a sheet of paper ending with a small firm tap of the pen tip on the table, extreme close-up, dry. Begins immediately. No music, no voices."),
],
"fx6":[
 ("a-mahjong2",30,"Heard from the street below through an open upstairs window: hard mahjong tiles being washed and shuffled in circles on a wooden table, dense clattering, then stacked and clicked down one after another, then shuffled again. Only the tiles, continuous for the entire clip, slight outdoor echo. Nobody speaks. No people, no voices, no murmur, no music."),
 ("f-cat",2,"One single short curious meow from a small cat, close, outdoors at night, dry. Only one meow. Begins immediately. No music, no human voices."),
 ("f-paper",2,"One large sheet of thin paper lifted and settling, a soft quick rustle, close, dry, intimate. Begins immediately. No music, no voices."),
],
"fx7":[
 ("f-tram3",12,"Standing right beside the track while a very long old electric street tram keeps rolling by in rain: heavy continuous low rumble, steel wheels grinding on steel rails, regular clack of rail joints, old wooden body rattling, wet spray. Absolutely constant level and constant distance from the first instant to the last, no approach, no fade, no stop. No bell, no music, no voices."),
 ("f-bell2",3,"The heavy bronze warning gong of an old street tram, stamped on twice with a foot pedal: DING-ding, two firm strikes three tenths of a second apart, medium-low pitch, round, full, slightly clanky, ringing out for two seconds. Outdoors, alone, nothing else. Begins immediately. No music, no voices."),
 ("f-dooropen2",2.5,"A glass shop door swinging open and staying open: a palm lands on a metal push plate, the rubber seal unsticks with a soft pop, then a smooth pneumatic hinge creaks and sighs outward for a second. It never closes, no slam, no latch. Close, dry. Begins immediately. No bell, no rain, no music, no voices."),
],
"fx8":[
 ("f-paper2",2,"A large thin sheet of paper lifted by one corner and laid flat again, one soft smooth airy flutter, no crumpling, no crackle. Close, dry, intimate. Begins immediately. No music, no voices."),
 ("f-neonbuzz",5,"Extreme close-up of a large old neon sign transformer buzzing loudly: strong harsh 100 hertz electrical buzz and hum with fizzing glass tube, constant level from the first instant to the last. No clicks. No music, no voices."),
 ("f-rub",5,"Extreme close-up, loud: a bare palm and fingers wiping steam off a wet cold window pane in continuous circles, wet rubbing with small rubbery squeaks, never pausing for the entire clip. Dry room. Begins immediately. No music, no voices."),
],
}
b=sys.argv[1]
print("""Use the audiogen plugin skill `audiogen:generate-audio` (read its SKILL.md first). Generate exactly %d separate clips with `generate_audio`, one after the other, one take each, using the given seconds and description verbatim (you may add matching keywords/genres/instruments). These are original works for a personal web page; do not reference any existing artist, film or song. Save each original WAV and its .dat into the current working directory under the given base name. If one clip fails or is blocked, note it and carry on with the others; do not retry a blocked one. When finished, listen to each take and print a short table: name, duration, what you actually hear, any fault (click, clipping, voices, wrong instrument, tempo drift, whether the described event order is right). Never print base64, signed URLs or task IDs.

"""%len(C[b]))
for n,s,d in C[b]: print(f"- base name: {n}\n  seconds: {s}\n  description: {d}\n")
