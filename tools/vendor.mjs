// Vendor step, run once: node tools/vendor.mjs <npmdir>
// three 0.188.0 (only what the page uses) and rapier3d-compat 0.21.0 with its wasm pulled out and gzipped.
import { build } from 'esbuild'; import fs from 'node:fs'; import zlib from 'node:zlib'; import path from 'node:path';
const N = process.argv[2], T = path.join(N, 'three-0.188.0/package'), R = path.join(N, 'dimforge-rapier3d-compat-0.21.0/package');
const names = `WebGLRenderer WebGLRenderTarget Scene Mesh BufferGeometry BufferAttribute InstancedBufferGeometry InstancedBufferAttribute InstancedInterleavedBuffer InterleavedBufferAttribute RawShaderMaterial
PerspectiveCamera OrthographicCamera Camera DataArrayTexture DataTexture Texture CanvasTexture Vector2 Vector3 Vector4 Quaternion Euler Matrix4 Color Raycaster Plane
GLSL3 HalfFloatType FloatType UnsignedByteType RGBAFormat LinearFilter LinearMipmapLinearFilter NearestFilter RepeatWrapping ClampToEdgeWrapping
SRGBColorSpace LinearSRGBColorSpace NoColorSpace NoBlending NormalBlending AdditiveBlending CustomBlending FrontSide BackSide DoubleSide DynamicDrawUsage REVISION`.split(/\s+/);
fs.writeFileSync('vendor/_three.js', `export {${names.join(',')}} from ${JSON.stringify(path.resolve(T, 'build/three.module.js').replaceAll('\\', '/'))};`);
await build({ entryPoints: ['vendor/_three.js'], bundle: true, minify: true, format: 'esm', outfile: 'vendor/three.js', legalComments: 'none', banner: { js: '/* three.js r188, MIT, https://threejs.org */' } });
let s = fs.readFileSync(path.join(R, 'dist/rapier.mjs'), 'utf8');
s = s.replace(/module_or_path:\w+\.toByteArray\("AGFzbQ[^"]*"\)\.buffer/, 'module_or_path:globalThis.__rapierWasm').replace(/\/\/# sourceMappingURL.*/, '');
if (s.length > 1e6) throw new Error('wasm not removed');
fs.writeFileSync('vendor/_rapier.js', s);
await build({ stdin: { contents: `export {init,World,RigidBodyDesc,ColliderDesc} from './_rapier.js'`, resolveDir: path.resolve('vendor') }, bundle: true, minify: true, format: 'esm', outfile: 'vendor/rapier.js', banner: { js: '/* rapier3d-compat 0.21.0, Apache-2.0, https://rapier.rs */' } });
fs.writeFileSync('vendor/rapier.wasm.gz', zlib.gzipSync(fs.readFileSync(path.join(R, 'dist/rapier_wasm3d_bg.wasm')), { level: 9 }));
for (const f of ['_three.js', '_rapier.js']) fs.unlinkSync('vendor/' + f);
for (const f of fs.readdirSync('vendor')) console.log(f, fs.statSync('vendor/' + f).size, zlib.gzipSync(fs.readFileSync('vendor/' + f)).length);
