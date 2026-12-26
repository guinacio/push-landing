// Does the pointer's ray cross this piece of wall? Walls run along the street at x = X, between z0 and z1 (z0 < z1) and y0 and y1.
export function onWall(ray, X, z0, z1, y0 = 0, y1 = 9) { const t = ray && (X - ray.origin.x) / ray.direction.x; if (!(t > 0)) return null; const y = ray.origin.y + ray.direction.y * t, z = ray.origin.z + ray.direction.z * t; return y > y0 && y < y1 && z > z0 && z < z1 ? [y, z] : null; }
export const hand = b => { document.getElementById('view').style.cursor = b ? 'pointer' : ''; };
