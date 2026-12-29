const W: usize = 512;
const N: usize = 262144;

// Fixed-point water diffusion with two mobile pigments and two stain layers.
// Each cell: water, blue, ochre, bound blue, bound ochre.
fn simulate(input: &[u8], out: &mut [u8]) {
    let mut a = vec![0i32; N * 5];
    let mut b = vec![0i32; N * 5];
    let mut i = 0usize;
    while i < N {
        a[i * 5] = (input[i * 4] as i32) * 256;
        a[i * 5 + 1] = (input[i * 4 + 1] as i32) * 256;
        a[i * 5 + 2] = (input[i * 4 + 2] as i32) * 256;
        i += 1;
    }
    let mut step = 0usize;
    let mut frame = 0usize;
    while step <= 160 {
        if step == 0 || step == 40 || step == 160 {
            i = 0;
            while i < N {
                let mut c = 1usize;
                while c <= 2 {
                    let v = (a[i * 5 + c] + a[i * 5 + c + 2]) / 256;
                    out[(frame * N + i) * 2 + c - 1] = if v > 255 { 255 } else { v as u8 };
                    c += 1;
                }
                i += 1;
            }
            frame += 1;
        }
        if step == 160 {
            break;
        }
        let (src, dst) = if step % 2 == 0 {
            (&a, &mut b)
        } else {
            (&b, &mut a)
        };
        i = W + 1;
        while i < N - W - 1 {
            if i % W == 0 || i % W == W - 1 {
                i += 1;
                continue;
            }
            let k = i * 5;
            let water = src[k];
            let tooth = input[i * 4 + 3] as i32;
            if water == 0 && src[k - 5] + src[k + 5] + src[k - W * 5] + src[k + W * 5] == 0 {
                dst[k] = 0;
                dst[k + 1] = 0;
                dst[k + 2] = 0;
                dst[k + 3] = src[k + 3] + src[k + 1];
                dst[k + 4] = src[k + 4] + src[k + 2];
                i += 1;
                continue;
            }
            let mut dw = 0i32;
            let mut blue = src[k + 1];
            let mut gold = src[k + 2];
            let mut d = 0usize;
            while d < 4 {
                let j = if d == 0 {
                    i - 1
                } else if d == 1 {
                    i + 1
                } else if d == 2 {
                    i - W
                } else {
                    i + W
                };
                let z = j * 5;
                let delta = src[z] - water;
                let conduct = 48 + (tooth + input[j * 4 + 3] as i32) / 4;
                dw += (delta * conduct) / 1024;
                let wet = if water < src[z] { water } else { src[z] };
                let mix = (wet / 256) * conduct / 256;
                let from = if delta > 0 { z } else { k };
                let flow = delta / 1024;
                blue += ((src[z + 1] - src[k + 1]) * mix) / 1024 + flow * src[from + 1] / 1024;
                gold += ((src[z + 2] - src[k + 2]) * mix) / 1024 + flow * src[from + 2] / 1024;
                d += 1;
            }
            let next = water + dw - 100 - tooth;
            dst[k] = if next > 0 { next } else { 0 };
            let rate = if next < 3500 {
                256
            } else {
                2 + (255 - tooth) / 58
            };
            let p = blue * rate / 256;
            let q = gold * rate / 256;
            dst[k + 1] = blue - p;
            dst[k + 2] = gold - q;
            dst[k + 3] = src[k + 3] + p;
            dst[k + 4] = src[k + 4] + q;
            i += 1;
        }
        step += 1;
    }
}
/// # Safety
/// Input is a 512-square array of water, cool pigment, warm pigment,
/// paper tooth. Output is three 512-square frames with two pigments.
/// Caller owns both buffers for this call and they must not overlap.
#[no_mangle]
pub unsafe extern "C" fn bleed_v1(data: *const u8, out: *mut u8) {
    simulate(
        std::slice::from_raw_parts(data, N * 4),
        std::slice::from_raw_parts_mut(out, N * 6),
    );
}
