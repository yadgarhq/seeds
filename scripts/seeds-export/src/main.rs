//! `/seeds-export <dest> [src]` copies the corpus tree `src` (default `/seeds`)
//! into `dest` and exits 0. The image is `FROM scratch`, so there is no `cp`.
//! Exit 1: copy failed. Exit 2: usage.

use std::fs;
use std::io;
use std::path::Path;
use std::process::ExitCode;

fn copy_tree(src: &Path, dest: &Path) -> io::Result<()> {
    fs::create_dir_all(dest)?;
    for entry in fs::read_dir(src)? {
        let entry = entry?;
        let to = dest.join(entry.file_name());
        if entry.file_type()?.is_dir() {
            copy_tree(&entry.path(), &to)?;
        } else {
            fs::copy(entry.path(), &to)?;
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() || args.len() > 2 {
        eprintln!("usage: seeds-export <dest> [src]");
        return ExitCode::from(2);
    }
    let src = args.get(1).map_or("/seeds", String::as_str);
    match copy_tree(Path::new(src), Path::new(&args[0])) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("seeds-export: {src} -> {}: {e}", args[0]);
            ExitCode::from(1)
        }
    }
}
