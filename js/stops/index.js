/* Nine shops, a door, a look back and the credits. Each is an object with any of these:
     setup(app)                 once, before the physics starts: add bodies, make pools
     enter() leave()            you have arrived, you have gone
     act(name, button)          a ringed word was pressed
     consider(name | null)      a ringed word is being thought about
     aim(ray | null)  tap(ray)  the pointer is over the street, or has pressed it
     tick(dt, t, here)          every frame
     pose(t, paper, opt)        put your things where they are at time t; `paper` means this is for the drawing
     view(t)                    what the sheet looks at, if not the same thing you do: { k, t, past, state }
     notes(sheet, at, t)        pen on top of the drawing; at(x, y, z) gives a point on it, or null
     before(t2, view)           last word before the drawing is made, t2 being the moment it shows
     hold(name, down)           a word that wants to be held rather than pressed
     press(ray, e)  release(e)  a finger or button goes down on the street, and comes up
     forget()                   be as you were when somebody first walked up: the Wipers ask for it
   They are copied when they are loaded, so no getters: a getter would be read once, then.
   Nothing outside this folder knows what a Watcher is. */
export const IDS = ['door', 'watchers', 'movers', 'pushers', 'shadows', 'sniffs', 'shifters', 'bleeders', 'stitches', 'wipers', 'further', 'credits'];
import { again } from '../get.js';
const FILES = import.meta.url.replace(/index\.js.*$/, '');
export const load = () => Promise.all(IDS.map(async id => { try { return { id, ...(await again(() => import(`${FILES}${id}.js`))).default }; } catch (e) { if (!/Failed to fetch|error loading|Importing a module/i.test(e.message)) console.error(id, e); return { id }; } }));
