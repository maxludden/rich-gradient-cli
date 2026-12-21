cat <<'EOF' | gradient - --usage --colors cyan,magenta
Usage: mytool [OPTIONS] <FILE>

Render a file.

Options:
  -o, --output <PATH>  Write the result to PATH
  -q, --quiet          Print nothing but errors
  -h, --help           Show this message and exit
EOF
