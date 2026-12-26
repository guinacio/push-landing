// Times the graphics chip itself for a moment, because the frame rate only says "60" however bored the chip is.
export class Meter {
  constructor(gl, want = 40) { this.gl = gl; this.want = want; this.e = gl.getExtension('EXT_disjoint_timer_query_webgl2'); this.q = []; this.ms = []; }
  // forget the answer and measure once more; a question already on its way to the chip is left to finish
  again() { this.ms = []; this.told = false; }
  get done() { return !this.e || this.ms.length >= this.want; }
  begin() { if (this.done || this.open || this.q.length > 6) return; this.open = this.gl.createQuery(); this.gl.beginQuery(this.e.TIME_ELAPSED_EXT, this.open); }
  // returns the median once, when there is enough to go on
  end() {
    const { gl, e } = this; if (this.open) { gl.endQuery(e.TIME_ELAPSED_EXT); this.q.push(this.open); this.open = null; }
    while (this.q.length && gl.getQueryParameter(this.q[0], gl.QUERY_RESULT_AVAILABLE)) { const x = this.q.shift(), t = gl.getQueryParameter(x, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(x); if (!gl.getParameter(e.GPU_DISJOINT_EXT) && t > 0) this.ms.push(t); }
    if (this.told || !this.done || !this.ms.length) return 0; this.told = true; return this.ms.sort((a, b) => a - b)[this.ms.length >> 1];
  }
}
