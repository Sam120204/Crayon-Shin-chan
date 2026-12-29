import * as THREE from 'three';

/**
 * Animated retro CRT broadcast texture of Action Kamen (动感超人) for the Nohara living room TV.
 */
export class ActionKamenTVTexture {
  public readonly canvas: HTMLCanvasElement;
  public readonly ctx: CanvasRenderingContext2D;
  public readonly texture: THREE.CanvasTexture;
  private elapsed = 0;

  constructor() {
    this.canvas = document.createElement('canvas');
    this.canvas.width = 256;
    this.canvas.height = 192;
    const ctx = this.canvas.getContext('2d');
    if (!ctx) throw new Error('Could not initialize 2D canvas for TV screen');
    this.ctx = ctx;

    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.draw(0);
  }

  public update(delta: number) {
    this.elapsed += delta;
    this.draw(this.elapsed);
    this.texture.needsUpdate = true;
  }

  private draw(t: number) {
    const { ctx, canvas } = this;
    const w = canvas.width;
    const h = canvas.height;
    const cx = w / 2;
    const cy = h / 2 - 4;

    // Bright anime sky blue background
    ctx.fillStyle = '#1B9CFC';
    ctx.fillRect(0, 0, w, h);

    // Spinning golden action sunburst rays
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(t * 1.4);
    for (let i = 0; i < 12; i++) {
      ctx.rotate(Math.PI / 6);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(-16, -160);
      ctx.lineTo(16, -160);
      ctx.closePath();
      ctx.fillStyle = i % 2 === 0 ? 'rgba(255, 224, 66, 0.72)' : 'rgba(255, 255, 255, 0.25)';
      ctx.fill();
    }
    ctx.restore();

    // Stylized Action Kamen Hero Bust (bouncing!)
    const bounce = Math.sin(t * 7) * 5;
    ctx.save();
    ctx.translate(cx, cy + 8 + bounce);

    // Hero cape
    ctx.fillStyle = '#E63935';
    ctx.beginPath();
    ctx.moveTo(-42, 16);
    ctx.lineTo(-56, 66);
    ctx.lineTo(56, 66);
    ctx.lineTo(42, 16);
    ctx.closePath();
    ctx.fill();

    // Blue armor torso
    ctx.fillStyle = '#2B6CB0';
    ctx.beginPath();
    ctx.roundRect(-28, 12, 56, 48, 12);
    ctx.fill();

    // Yellow "A" emblem
    ctx.fillStyle = '#FCD12A';
    ctx.beginPath();
    ctx.arc(0, 34, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#E63935';
    ctx.font = 'bold 16px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('A', 0, 40);

    // Helmet
    ctx.fillStyle = '#2E86DE';
    ctx.beginPath();
    ctx.arc(0, -14, 28, 0, Math.PI * 2);
    ctx.fill();

    // Visor & smile
    ctx.fillStyle = '#FCD12A';
    ctx.beginPath();
    ctx.roundRect(-22, -24, 44, 14, 6);
    ctx.fill();
    ctx.fillStyle = '#FFE0BD';
    ctx.beginPath();
    ctx.arc(0, -3, 14, 0, Math.PI);
    ctx.fill();
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.arc(0, -1, 8, 0, Math.PI);
    ctx.fill();

    // Glowing Action Beam spark
    const pulse = 0.6 + 0.4 * Math.sin(t * 14);
    ctx.fillStyle = `rgba(255, 245, 120, ${pulse})`;
    ctx.beginPath();
    ctx.arc(46, 8, 12 + pulse * 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Retro TV caption bar
    ctx.fillStyle = 'rgba(20, 24, 34, 0.78)';
    ctx.fillRect(0, h - 34, w, 34);
    ctx.fillStyle = '#FCD12A';
    ctx.font = 'bold 15px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('⚡ ACTION KAMEN! 动感超人!', cx, h - 12);

    // Subtle CRT scanlines
    ctx.fillStyle = 'rgba(0, 0, 0, 0.12)';
    for (let y = 0; y < h; y += 4) {
      ctx.fillRect(0, y, w, 1);
    }
  }

  public dispose() {
    this.texture.dispose();
  }
}
