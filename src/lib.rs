use pyo3::prelude::*;

/// A Python module implemented in Rust.
#[pymodule]
mod mandel_rs {
    use numpy::ndarray::Array2;
    use numpy::{Element, IntoPyArray, PyArray2};
    use pyo3::prelude::*;
    use rayon::prelude::*;

    /// One step of the rule z = z*z + c
    /// z = zx + zy*i and c = cx + cy*i, each stored as two f64 numbers.
    /// Returns the new z as (zx, zy).
    #[pyfunction]
    fn step(zx: f64, zy: f64, cx: f64, cy: f64) -> (f64, f64) {
        // z*z = (zx*zx - zy*zy) + (2*zx*zy)*i, because i*i = -1
        let new_zx = (zx * zx) - (zy * zy) + cx;
        let new_zy = 2.0 * zx * zy + cy;
        (new_zx, new_zy)
    }

    /// Number of steps until z gets larger than 2, for the point c = cx + cy*i.
    /// Returns max_iter if z stays small for max_iter steps
    /// (then we count the point as inside the Mandelbrot set).
    #[pyfunction]
    fn escape_count(cx: f64, cy: f64, max_iter: u32) -> u32 {
        // Mandelbrot set always starts at z = 0
        julia_count(0.0, 0.0, cx, cy, max_iter)
    }

    /// Number of steps until z gets larger than 2, starting at z = zx + zy*i,
    /// with the fixed number c = cx + cy*i.
    /// Returns max_iter if z stays small for max_iter steps
    /// then we count the starting point as inside Julia set of c
    #[pyfunction]
    fn julia_count(mut zx: f64, mut zy: f64, cx: f64, cy: f64, max_iter: u32) -> u32 {
        let mut n = 0;
        // |z| > 2 is the same as (zx*zx) + (zy*zy) > 4 (without square root)
        while n < max_iter && (zx * zx) + (zy * zy) <= 4.0 {
            (zx, zy) = step(zx, zy, cx, cy);
            n += 1;
        }
        n
    }

    /// Same count as escape_count, but returns max_iter at once for points
    /// inside the main cardioid or the period-2 bulb, without running the loop.
    #[pyfunction]
    fn escape_count_fast(cx: f64, cy: f64, max_iter: u32) -> u32 {
        if in_cardioid_or_bulb(cx, cy) {
            return max_iter;
        }
        escape_count(cx, cy, max_iter)
    }

    /// Escape radius for smooth_count, squared. With a large radius, each
    /// further step squares |z| almost exactly, so colors have no steps.
    const SMOOTH_RADIUS_SQ: f64 = 256.0 * 256.0;

    /// A fractional escape count for the point c = cx + cy*i, for colors without bands: n+1- log2(log |z|),
    /// with n the steps until |z| > 256. Returns max_iter for points that don't escape.
    #[pyfunction]
    fn smooth_count(cx: f64, cy: f64, max_iter: u32) -> f64 {
        if in_cardioid_or_bulb(cx, cy) {
            return max_iter as f64;
        }
        // mandelbrot set always starts at z = 0
        julia_smooth(0.0, 0.0, cx, cy, max_iter)
    }

    /// A fractional count like smooth_count, but starting at z = zx + zy*i,
    /// with the fixed number c = cx + cy*i, for smooth colors of a Julia set.
    /// Returns max_iter for points that don't escape.
    #[pyfunction]
    fn julia_smooth(mut zx: f64, mut zy: f64, cx: f64, cy: f64, max_iter: u32) -> f64 {
        let mut n = 0;
        while n < max_iter && (zx * zx) + (zy * zy) <= SMOOTH_RADIUS_SQ {
            (zx, zy) = step(zx, zy, cx, cy);
            n += 1;
        }
        if n == max_iter {
            return max_iter as f64;
        }
        // log |z| = 0.5 * log(|z|^2), so no square root is needed
        let log_abs_z = 0.5 * ((zx * zx) + (zy * zy)).ln();
        n as f64 + 1.0 - log_abs_z.ln() / std::f64::consts::LN_2
    }

    /// Escape counts for one row of pixels at height cy.
    /// The row covers x_min..x_max and has `n_cols` pixels.
    /// Returns one count per pixel, from left to right.
    #[pyfunction]
    fn row_counts(n_cols: usize, x_min: f64, x_max: f64, cy: f64, max_iter: u32) -> Vec<u32> {
        row_counts_with(escape_count, n_cols, x_min, x_max, cy, max_iter)
    }

    /// Values for one row of n_cols pixels at height cy.
    /// `count` computes the value for one pixel, for example escape_count.
    /// It can also be a closure that captures more values.
    /// T is the type it returns (u32 or f64).
    fn row_counts_with<T>(
        count: impl Fn(f64, f64, u32) -> T,
        n_cols: usize,
        x_min: f64,
        x_max: f64,
        cy: f64,
        max_iter: u32,
    ) -> Vec<T> {
        // width of one pixel on the plane
        let dx = (x_max - x_min) / n_cols as f64;
        let mut counts = Vec::with_capacity(n_cols);
        for col in 0..n_cols {
            // + 0.5: the middle of each pixel
            let cx = x_min + ((col as f64 + 0.5) * dx);
            counts.push(count(cx, cy, max_iter));
        }
        counts
    }

    /// Escape counts for the whole image: n_rows rows of n_cols pixels.
    /// The image covers x_min..x_max (left to right) and y_min..y_max (bottom to top).
    /// Returns a list of rows, top row first. Each row is a list of counts.
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_counts(
        py: Python<'_>,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Vec<Vec<u32>> {
        py.detach(|| {
            // height of one row on the plane
            let dy = (y_max - y_min) / n_rows as f64;
            let mut rows = Vec::with_capacity(n_rows);
            for row in 0..n_rows {
                // start at the top (y_max) and go down; + 0.5 = middle of the row
                let cy = y_max - (row as f64 + 0.5) * dy;
                rows.push(row_counts(n_cols, x_min, x_max, cy, max_iter));
            }
            rows
        })
    }

    /// Escape counts for the whole image, as a NumPy array of n_rows x n_cols.
    /// Same values as image_counts, but without building Python lists.
    // 8 arguments: clippy warns above 7, but here each one is needed
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_counts_array<'py>(
        py: Python<'py>,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<u32>> {
        // release GIL while computing: this part uses no Python objects
        let table = py.detach(|| {
            // height of one row on the plane
            let dy = (y_max - y_min) / n_rows as f64;
            // one flat list for all pixels: first row 0, then row 1, ...
            let mut counts = Vec::with_capacity(n_rows * n_cols);
            for row in 0..n_rows {
                // start at the top (y_max) and go down; + 0.5 = middle of the row
                let cy = y_max - (row as f64 + 0.5) * dy;
                counts.extend(row_counts(n_cols, x_min, x_max, cy, max_iter));
            }
            // the same numbers, seen as a table of n_rows x n_cols
            Array2::from_shape_vec((n_rows, n_cols), counts)
                .expect("counts has n_rows * n_cols values")
        });
        // GIL is back: now rust may create python object
        table.into_pyarray(py)
    }

    /// Values for the whole image, computed in parallel on all CPU cores.
    /// `count` is the function for one point, as in row_counts_with.
    /// T is the type it returns (u32 or f64).
    #[allow(clippy::too_many_arguments)]
    fn image_counts_with<'py, T: Clone + Element>(
        py: Python<'py>,
        count: impl Fn(f64, f64, u32) -> T + Sync,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<T>> {
        // release the GIL while computing: this part uses no Python objects
        let table = py.detach(|| {
            // height of one row on the plane
            let dy = (y_max - y_min) / n_rows as f64;
            // one task per row: rayon gives the tasks to the CPU cores
            let rows: Vec<Vec<T>> = (0..n_rows)
                .into_par_iter()
                .map(|row| {
                    // start at the top (y_max) and go down; + 0.5 = middle of the row
                    let cy = y_max - (row as f64 + 0.5) * dy;
                    row_counts_with(&count, n_cols, x_min, x_max, cy, max_iter)
                })
                .collect();
            // all rows one after another in one flat list
            let counts = rows.concat();
            // the same numbers, seen as a table of n_rows x n_cols
            Array2::from_shape_vec((n_rows, n_cols), counts)
                .expect("counts has n_rows * n_cols values")
        });
        // GIL is back: now Rust may create Python objects
        table.into_pyarray(py)
    }

    /// Same as image_counts_array, but the rows are computed in parallel
    /// On all CPU cores (with the Rust library rayon)
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_counts_parallel<'py>(
        py: Python<'py>,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<u32>> {
        image_counts_with(
            py,
            escape_count,
            n_cols,
            n_rows,
            x_min,
            x_max,
            y_min,
            y_max,
            max_iter,
        )
    }

    /// Same as image_counts_parallel, but with escape_count_fast: points inside
    /// the main cardioid or period-2 bulb don't run the loop
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_counts_fast<'py>(
        py: Python<'py>,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<u32>> {
        image_counts_with(
            py,
            escape_count_fast,
            n_cols,
            n_rows,
            x_min,
            x_max,
            y_min,
            y_max,
            max_iter,
        )
    }

    /// Smooth counts (see smooth_count) for the whole image, as a NumPy array of f64, computed on all CPU cores.
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_smooth<'py>(
        py: Python<'py>,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<f64>> {
        image_counts_with(
            py,
            smooth_count,
            n_cols,
            n_rows,
            x_min,
            x_max,
            y_min,
            y_max,
            max_iter,
        )
    }

    /// Escape counts for the Julia set of c = cx + cy*i, as a NumPy array of u32,
    /// computed on all CPU cores. Each pixel is the starting point z (see julia_count)
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_julia<'py>(
        py: Python<'py>,
        cx: f64,
        cy: f64,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<u32>> {
        image_counts_with(
            py,
            // c is the same for all pixel, so the closure captures it
            |zx, zy, max_iter| julia_count(zx, zy, cx, cy, max_iter),
            n_cols,
            n_rows,
            x_min,
            x_max,
            y_min,
            y_max,
            max_iter,
        )
    }

    /// Smooth counts (see julia_smooth) for the Julia set of c = cx + cy*i,
    /// as a NumPy array of f64, computed on all CPU cores.
    #[allow(clippy::too_many_arguments)]
    #[pyfunction]
    fn image_julia_smooth<'py>(
        py: Python<'py>,
        cx: f64,
        cy: f64,
        n_cols: usize,
        n_rows: usize,
        x_min: f64,
        x_max: f64,
        y_min: f64,
        y_max: f64,
        max_iter: u32,
    ) -> Bound<'py, PyArray2<f64>> {
        image_counts_with(
            py,
            |zx, zy, max_iter| julia_smooth(zx, zy, cx, cy, max_iter),
            n_cols,
            n_rows,
            x_min,
            x_max,
            y_min,
            y_max,
            max_iter,
        )
    }

    /// True if c = cx + cy*i is inside the main cardioid or the period-2 bulb
    /// These points are in the Mandelbrot set, so their escape count is max_iter
    #[pyfunction]
    fn in_cardioid_or_bulb(cx: f64, cy: f64) -> bool {
        // main cardioid: q * (q + x) <= cy*cy / 4, with x = cx - 1/4 and q = x*x + cy*cy
        let x = cx - 0.25;
        let q = x * x + cy * cy;
        let in_cardioid = q * (q + x) <= cy * cy * 0.25;
        // period-2 bulb: circle with center -1 and radius 1/4 (1/4 squared = 1/16)
        let in_bulb = (cx + 1.0) * (cx + 1.0) + cy * cy <= 0.0625;
        in_cardioid || in_bulb
    }
}
