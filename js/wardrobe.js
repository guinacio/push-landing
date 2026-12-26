// Who is on this street, and what they have on. Hong Kong, 28 degrees, raining since four.
// Two people walking the same way in the same lane never come nearer than their places in it; people of different lanes pass
// each other. So each lane has its own colours, and along a lane the same one does not come round again for a while.
// b body, h head, A top, B bottom, skin 0..1, hair 0 black 1 brown 2 grey 3 white, acc colour of bag, shoes or cap (0 black, 1 red,
// 2 navy, 3 tan, 4 green, 5 cream, 6 orange, 7 brown), pat 1 stripes 2 check 3 flowers 4 pinstripe 5 dots, bro umbrella,
// wait what they do in a queue, gait how they carry themselves.
export const HAS = { bagL: 1, bagR: 2, held: 4, specs: 8 };      // what may hang from a hand or sit on a nose
const { bagL, bagR, specs } = HAS;
const NAVY = [.034, .048, .100], INK = [.040, .042, .055], KHAKI = [.235, .185, .110], DENIM = [.070, .105, .185], STONE = [.300, .285, .250], BLACK = [.030, .030, .034], WHITE = [.52, .53, .55];
export const BROLLY = { black: [.028, .028, .034], navy: [.035, .060, .150], grey: [.200, .210, .225], bottle: [.035, .120, .080], wine: [.180, .030, .045], red: [.520, .040, .035], yellow: [.640, .430, .050], cream: [.480, .440, .360], plum: [.180, .070, .170], sky: [.200, .320, .440], tan: [.300, .200, .110], rose: [.450, .180, .190] };
const old = { lean: .13, nod: .10, arms: .6, crouch: .012 }, stout = { arms: .75, wide: .035 }, brisk = { lean: .03, arms: .9 }, slack = { lean: .05, nod: .06, arms: 1.15, wide: .015 };
export const LOOKS = {
  // the fourteen who can hear what the billboard says; lanes go 0 1 2 0 1 2
  near: [
    { b: 'dress', h: 'bob', A: [.400, .245, .050], B: BLACK, skin: .10, acc: 3, bro: 'navy', size: .955, wait: 'phone' },
    { b: 'office', h: 'crop', A: [.225, .335, .455], B: INK, skin: .25, pat: 4, has: bagR | specs, bro: 'black', size: 1.01, wait: 'lean', gait: brisk },
    { b: 'uncle', h: 'bald', A: [.50, .485, .435], B: KHAKI, skin: .80, hair: 2, acc: 2, has: bagR, size: .945, walk: 'back', wait: 'folded', gait: old },
    { b: 'student', h: 'pony', A: WHITE, B: [.095, .150, .265], skin: .15, acc: 2, bro: 'sky', size: .925, wait: 'phone', gait: slack },
    { b: 'auntie', h: 'perm', A: [.050, .195, .200], B: BLACK, skin: .45, acc: 7, pat: 3, has: bagR, bro: 'wine', size: .915, wait: 'lean', gait: stout },
    { b: 'mac', h: 'crop', A: [.640, .450, .040], B: BLACK, skin: .30, acc: 4, size: .99, wait: 'folded' },
    { b: 'tee', h: 'cap', A: NAVY, B: STONE, skin: .50, acc: 6, size: 1.035, wait: 'hip', gait: slack },
    { b: 'dress', h: 'pony', A: [.330, .052, .040], B: BLACK, skin: .20, acc: 5, pat: 5, bro: 'grey', size: .965, walk: 'mother', wait: 'mother' },
    { b: 'auntie', h: 'perm', A: [.300, .220, .375], B: INK, skin: .55, hair: 2, acc: 0, pat: 3, size: .905, walk: 'pull', wait: 'neck', cart: 1, gait: stout },
    { b: 'office', h: 'bald', A: [.50, .50, .50], B: NAVY, skin: .35, hair: 2, acc: 0, has: bagR | specs, bro: 'bottle', size: .985, wait: 'lean' },
    { b: 'tee', h: 'bob', A: [.500, .445, .340], B: DENIM, skin: .15, acc: 5, pat: 1, bro: 'yellow', size: .945, wait: 'phone' },
    { b: 'student', h: 'bob', A: [.330, .420, .500], B: [.330, .420, .500], skin: .15, acc: 1, size: .70, head: 1.24, walk: 'child', wait: 'child', with: 7 },
    { b: 'tee', h: 'crop', A: [.040, .125, .080], B: BLACK, skin: .40, acc: 5, pat: 2, bro: 'black', size: 1.0, wait: 'neck', gait: brisk },
    { b: 'tee', h: 'bald', A: [.060, .060, .070], B: KHAKI, skin: .60, hair: 3, acc: 7, has: specs, bro: 'tan', size: .95, walk: 'back', wait: 'hip', gait: old },
  ],
  long: [
    { b: 'office', h: 'crop', A: [.130, .175, .225], B: BLACK, skin: .30, pat: 4, has: bagR, bro: 'black', size: 1.02, gait: brisk },
    { b: 'dress', h: 'bob', A: [.330, .215, .120], B: BLACK, skin: .10, acc: 0, bro: 'bottle', size: .95 },
    { b: 'tee', h: 'cap', A: [.165, .170, .070], B: BLACK, skin: .55, acc: 0, size: 1.03, walk: 'straps', gait: slack },
    { b: 'auntie', h: 'perm', A: [.500, .290, .290], B: INK, skin: .45, acc: 7, pat: 3, has: bagR, bro: 'plum', size: .91, gait: stout },
    { b: 'tee', h: 'crop', A: [.215, .165, .200], B: DENIM, skin: .35, acc: 5, bro: 'navy', size: .99, pose: 'phone' },
    { b: 'tee', h: 'bald', A: [.210, .365, .290], B: KHAKI, skin: .65, hair: 2, acc: 0, pat: 2, size: .94, walk: 'back', gait: old },
    { b: 'dress', h: 'pony', A: [.125, .024, .036], B: BLACK, skin: .15, acc: 5, bro: 'cream', size: .97 },
    { b: 'office', h: 'bald', A: [.400, .390, .300], B: INK, skin: .40, hair: 2, has: bagR | specs, bro: 'grey', size: .98 },
    { b: 'mac', h: 'crop', A: [.360, .430, .480], B: BLACK, skin: .45, acc: 0, size: .97 },
    { b: 'student', h: 'bob', A: WHITE, B: [.130, .030, .040], skin: .15, acc: 0, bro: 'red', size: .93, gait: slack },
    { b: 'auntie', h: 'perm', A: [.060, .060, .075], B: BLACK, skin: .55, hair: 1, acc: 1, pat: 5, has: bagR, bro: 'tan', size: .92, gait: stout },
    { b: 'dress', h: 'bob', A: [.470, .175, .105], B: BLACK, skin: .20, hair: 1, acc: 3, size: .955, walk: 'ear' },
    { b: 'tee', h: 'crop', A: NAVY, B: STONE, skin: .45, acc: 5, pat: 1, bro: 'navy', size: 1.01, gait: brisk },
  ],
  right: [
    { b: 'office', h: 'crop', A: WHITE, B: BLACK, skin: .25, has: bagR | specs, bro: 'navy', size: 1.0, gait: brisk },
    { b: 'auntie', h: 'perm', A: [.300, .220, .375], B: INK, skin: .50, hair: 2, acc: 0, pat: 3, bro: 'wine', cart: 1, walk: 'pull', size: .91, gait: stout },
    { b: 'tee', h: 'bob', A: [.470, .175, .105], B: DENIM, skin: .15, acc: 5, size: .94, walk: 'phone' },
    { b: 'mac', h: 'crop', A: [.640, .450, .040], B: BLACK, skin: .35, acc: 0, size: .98 },
    { b: 'tee', h: 'cap', A: [.060, .060, .070], B: KHAKI, skin: .55, acc: 1, bro: 'black', size: 1.03, gait: slack },
    { b: 'uncle', h: 'bald', A: [.50, .485, .435], B: NAVY, skin: .85, hair: 3, acc: 6, has: bagR, size: .93, walk: 'back', gait: old },
    { b: 'dress', h: 'bob', A: [.040, .125, .080], B: BLACK, skin: .10, acc: 5, pat: 5, bro: 'cream', size: .955 },
  ],
  far: [
    { b: 'tee', h: 'crop', A: NAVY, B: STONE, skin: .40, acc: 5, bro: 'grey', size: 1.0, gait: brisk },
    { b: 'dress', h: 'pony', A: [.225, .335, .455], B: BLACK, skin: .15, acc: 3, bro: 'rose', size: .96 },
    { b: 'auntie', h: 'perm', A: [.440, .150, .100], B: INK, skin: .50, acc: 7, pat: 3, has: bagR | bagL, size: .91, gait: stout },
    { b: 'student', h: 'pony', A: WHITE, B: [.060, .125, .095], skin: .15, acc: 4, bro: 'yellow', size: .92, gait: slack },
    { b: 'office', h: 'bald', A: [.330, .215, .120], B: BLACK, skin: .35, hair: 2, has: bagR | specs, bro: 'black', size: .99 },
    { b: 'tee', h: 'bald', A: [.165, .170, .070], B: KHAKI, skin: .60, hair: 3, acc: 0, size: .95, walk: 'back', gait: old },
  ],
};
// Some have nowhere to be. Place, heading, attitude; a seat if they brought a stool.
export const STANDING = [
  { at: [-5.92, .14, -35.05], yaw: 1.35, pose: 'smoke', who: { b: 'cook', h: 'cap', A: [.50, .49, .46], B: [.10, .10, .11], skin: .50, acc: 5, size: .99 } },
  { at: [-5.55, .14, -14.75], yaw: 1.15, pose: 'lap', stool: 1, who: { b: 'uncle', h: 'bald', A: [.30, .40, .46], B: NAVY, skin: .85, hair: 3, acc: 0, size: .95, gait: old } },
  { at: [5.80, .14, -23.75], yaw: -1.9, pose: 'folded', who: { b: 'tee', h: 'cap', A: [.215, .165, .200], B: KHAKI, skin: .60, acc: 2, size: 1.0 } },
  { at: [-5.85, .14, -74.30], yaw: 1.9, pose: 'phone', who: { b: 'dress', h: 'bob', A: [.030, .030, .036], B: BLACK, skin: .10, hair: 1, acc: 1, size: .965 } },
  { at: [5.85, .14, -84.75], yaw: -1.2, pose: 'smoke', who: { b: 'cook', h: 'cap', A: [.28, .36, .42], B: [.10, .10, .11], skin: .45, acc: 2, size: 1.01 } },
];
// On the tram: seat as [across, along, height], which way it looks. The lower benches have their backs to the windows.
const T = Math.PI / 2, ROW = k => 3.25 - .84 * k + .20;
export const RIDERS = [
  { at: [-.52, 3.42, 1.02], yaw: 0, pose: 'lap', who: { b: 'office', h: 'cap', A: [.110, .150, .200], B: INK, skin: .50, acc: 2 } },
  { at: [-.64, 2.20, 1.05], yaw: T, pose: 'phone', who: { b: 'dress', h: 'pony', A: [.330, .052, .040], B: BLACK, skin: .15, acc: 3, size: .96 } },
  { at: [-.64, -.45, 1.05], yaw: T, pose: 'lap', turn: .5, who: { b: 'auntie', h: 'perm', A: [.225, .300, .330], B: INK, skin: .45, hair: 2, pat: 3, acc: 0, size: .92 } },
  { at: [.64, 1.35, 1.05], yaw: -T, pose: 'phone', who: { b: 'tee', h: 'crop', A: [.420, .400, .330], B: DENIM, skin: .35, acc: 5, pat: 1 } },
  { at: [.64, -1.20, 1.05], yaw: -T, pose: 'lap', turn: -.45, who: { b: 'uncle', h: 'bald', A: [.40, .39, .36], B: KHAKI, skin: .80, hair: 3, acc: 2, size: .95 } },
  { at: [.64, ROW(0) - .02, 2.86], yaw: 0, pose: 'lap', turn: 1.0, who: { b: 'tee', h: 'bob', A: [.470, .175, .105], B: DENIM, skin: .10, acc: 5, size: .95 } },      // she has seen you
  { at: [.66, ROW(1), 2.86], yaw: 0, pose: 'lap', tip: -.17, nod: .30, tilt: -.25, who: { b: 'office', h: 'crop', A: [.400, .400, .410], B: INK, skin: .25, has: specs, size: 1.0 } },      // asleep on the glass
  { at: [-.66, ROW(2), 2.86], yaw: 0, pose: 'phone', turn: -.2, who: { b: 'student', h: 'pony', A: WHITE, B: [.095, .150, .265], skin: .15, acc: 1, size: .93 } }, { at: [-.27, ROW(2), 2.86], yaw: .2, pose: 'lap', turn: -.6, who: { b: 'student', h: 'bob', A: WHITE, B: [.095, .150, .265], skin: .15, acc: 2, size: .92 } },
  { at: [.62, ROW(4), 2.86], yaw: -.35, pose: 'lap', turn: .3, who: { b: 'tee', h: 'bald', A: [.040, .125, .080], B: KHAKI, skin: .60, hair: 2, acc: 0, size: .96 } }, { at: [-.64, ROW(5), 2.86], yaw: .3, pose: 'folded', turn: -.9, who: { b: 'tee', h: 'cap', A: [.060, .060, .070], B: BLACK, skin: .50, acc: 6 } },
];
