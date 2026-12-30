//! Exact accumulation for signed, finite binary64 weights.
//!
//! One unit is the smallest subnormal (2^-1074). A finite weight occupies at
//! most 2098 bits in those units. Another 64 bits cover any collection length
//! on supported targets. Separate signs allow cancellation before rounding.

const WORDS: usize = (2098_usize + 64).div_ceil(64);
const FRACTION: u64 = (1 << 52) - 1;

pub fn finite_sum(values: impl Iterator<Item = f64>) -> f64 {
    let mut positive = [0_u64; WORDS];
    let mut negative = [0_u64; WORDS];
    for value in values {
        let magnitude = if value.is_sign_negative() {
            &mut negative
        } else {
            &mut positive
        };
        add(magnitude, value.abs());
    }

    let is_negative = positive.iter().rev().cmp(negative.iter().rev()).is_lt();
    let (larger, smaller) = if is_negative {
        (&mut negative, positive)
    } else {
        (&mut positive, negative)
    };
    let mut borrow = false;
    for (word, subtrahend) in larger.iter_mut().zip(smaller) {
        (*word, borrow) = word.borrowing_sub(subtrahend, borrow);
    }
    let result = rounded(larger);
    if is_negative { -result } else { result }
}

fn add(words: &mut [u64; WORDS], value: f64) {
    let [first, second, ..] = value.to_be_bytes();
    let exponent = u16::from_be_bytes([first, second]) >> 4;
    // Subnormals share the first normal exponent but have no implicit one.
    let significand = (value.to_bits() & FRACTION) | (u64::from(exponent != 0) << 52);
    let shift = usize::from(exponent.saturating_sub(1));
    let offset = shift % 64;
    let mut remaining = significand << offset;
    let mut high = if offset == 0 {
        0
    } else {
        significand >> (64 - offset)
    };
    for word in &mut words[shift / 64..] {
        let carry;
        (*word, carry) = word.overflowing_add(remaining);
        remaining = high + u64::from(carry);
        if remaining == 0 {
            break;
        }
        high = 0;
    }
}

fn rounded(words: &[u64; WORDS]) -> f64 {
    let Some(last) = words.iter().rposition(|&word| word != 0) else {
        return 0.0;
    };
    let bits = last * 64 + (64 - words[last].leading_zeros() as usize);
    if bits <= 53 {
        // Subnormals and the smallest normal bin already have the right bits.
        return f64::from_bits(words[0]);
    }
    if bits > 2098 {
        return f64::INFINITY;
    }

    // Keep the top 53 bits and one rounding bit. Everything below that
    // distinguishes an exact tie from a value above the midpoint.
    let shift = bits - 54;
    let (index, offset) = (shift / 64, shift % 64);
    let mut top = words[index] >> offset;
    if offset != 0 {
        top |= words[index + 1] << (64 - offset);
    }
    let lower =
        words[index] & ((1_u64 << offset) - 1) != 0 || words[..index].iter().any(|&word| word != 0);
    let round_up = top & 1 != 0 && (lower || top & 2 != 0);
    // The implicit one increments the biased exponent. Rounding can carry
    // into the next exponent, including infinity at the upper limit.
    let encoded = (((bits - 53) as u64) << 52) + (top >> 1) + u64::from(round_up);
    f64::from_bits(encoded)
}
