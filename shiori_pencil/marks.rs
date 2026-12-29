//! Ordered RGB pencil strokes. One call per batch, never per pixel.
use std::slice;

#[inline(always)]
fn dab(rgb: &mut [f32], paper: &[f32], index: usize, force: f64, c: &[f64]) {
    let f = (force * (1.0 + 0.095 * paper[index] as f64).max(0.35)).min(1.);
    let pixel = &mut rgb[index * 3..index * 3 + 3];
    for k in 0..3 {
        let x = pixel[k] as f64;
        pixel[k] = (x + f * (c[k] - x)) as f32;
    }
}

/// # Safety
/// Python owns non-overlapping contiguous buffers of 3*w*h and w*h f32s
/// and count*10 f64s. No other writer may access them until return.
#[no_mangle]
pub unsafe extern "C" fn paint_v1(
    out: *mut f32,
    grain: *const f32,
    w: usize,
    h: usize,
    commands: *const f64,
    count: usize,
) {
    let rgb = slice::from_raw_parts_mut(out, 3 * w * h);
    let paper = slice::from_raw_parts(grain, w * h);
    let lines = slice::from_raw_parts(commands, count * 10);
    for cmd in lines.chunks_exact(10) {
        let (x, y, dx, dy) = (cmd[0], cmd[1], cmd[2] - cmd[0], cmd[3] - cmd[1]);
        let n = dx.hypot(dy).ceil().max(1.) as usize;
        let radius = (cmd[7] * 0.5).max(0.52);
        for i in 0..=n {
            let t = i as f64 / n as f64;
            let a = (x + dx * t).round_ties_even();
            let b = (y + dy * t).round_ties_even();
            let force = cmd[8] * (0.966 + 0.034 * (cmd[9] + i as f64 * 0.059).sin());
            if radius <= 1. {
                if a >= 0. && b >= 0. && a < w as f64 && b < h as f64 {
                    dab(rgb, paper, b as usize * w + a as usize, force, &cmd[4..7]);
                }
                continue;
            }
            let bottom = ((b + radius).trunc() + 1.).min(h as f64) as usize;
            let right = ((a + radius).trunc() + 1.).min(w as f64) as usize;
            for j in (b - radius) as usize..bottom {
                for k in (a - radius) as usize..right {
                    let u = j as f64 - b;
                    let v = k as f64 - a;
                    let d = (u * u + v * v) / (radius * radius);
                    if d < 1. {
                        dab(
                            rgb,
                            paper,
                            j * w + k,
                            force * (1.7 * (1. - d)).min(1.),
                            &cmd[4..7],
                        );
                    }
                }
            }
        }
    }
}
mod water;
