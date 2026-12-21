![rich-gradient-cli](https://raw.githubusercontent.com/maxludden/rich-gradient-cli/master/docs/img/rich-gradient-cli.svg)

`gradient` prints text, files, URLs and stdin in your terminal with a color gradient. It is the command-line tool for [`rich-gradient`](https://github.com/maxludden/rich-gradient) and works like [`rich-cli`](https://github.com/Textualize/rich-cli): give it something to show and it picks how to render it.

```text
gradient [OPTIONS] [PATH,TEXT,URL, or '-']
```

```bash
gradient --colors 'red,#ff9900,#ffff00,lime,cyan' -s bold 'Hello gradient'
```

![text](https://raw.githubusercontent.com/maxludden/rich-gradient-cli/master/docs/img/commands/text.svg)

## Installation

`rich-gradient-cli` requires [Python](https://www.python.org/) 3.11 or newer.

With [uv](https://github.com/astral-sh/uv):

```shell
uv tool install rich-gradient-cli
```

With [pip](https://pip.pypa.io/):

```shell
pip install rich-gradient-cli
```

With [Homebrew](https://brew.sh), trust the tap first (Homebrew won't load formulae from a third-party tap until you do):

```shell
brew tap maxludden/tap
brew trust maxludden/tap
brew install maxludden/tap/rich-gradient-cli
```

New releases reach the Homebrew tap about a day after PyPI.

## Usage

Pass literal text, a file path, an `http(s)` URL, or `-` to read stdin:

```bash
gradient --colors 'red,#ff9900,#ffff00' "Gradient text that runs red, orange, yellow!"
gradient README.md                       # a file
gradient https://example.com/page.md     # a URL
cat notes.txt | gradient -               # stdin
```

### What gets rendered

The file extension picks the renderable. A mode flag overrides it.

| Input | Rendered as | Flag to force it |
|---|---|---|
| Literal text, stdin, `.txt` | Gradient text (Rich markup is parsed) | `-p`, `--print` |
| `.md`, `.markdown` | Markdown | `-m`, `--markdown` |
| `.rst` | reStructuredText | `--rst` |
| `.ipynb` | Jupyter notebook | `--ipynb` |
| `.json` | Pretty-printed JSON | `-J`, `--json` |
| `.csv`, `.tsv` | Table | `--csv` |
| Any other file | Syntax-highlighted code | `--syntax` |

Some modes are only available as flags: `--tree` (a directory, or lines of text, as a tree), `-u`/`--rule` (a rule titled with the text), `--columns`, `--spectrum` (the color palette) `--inspect` (a Python object) and `--usage` (`--help` output or a man page).

### Examples

```bash
gradient pyproject.toml -n -g                 # code with line numbers and indent guides
gradient data.csv --colors cyan,magenta       # CSV as a table
cat doc.rst | gradient - --rst                # reStructuredText from stdin
gradient "Title" --rule --colors blue,cyan    # a gradient rule
gradient "Heads up" --panel rounded --title Notice
gradient --tree src                           # a directory tree
gradient str --inspect                        # inspect a Python object
curl --help | gradient --usage -              # gradient-styled --help output
gradient --spectrum                           # show the full palette
gradient README.md --export-svg readme.svg    # also save as SVG (or -o file.html)
```

### Options at a glance

Options shared with `rich-cli` keep the same spelling, and gradient options are long-only. `-h LINES` means `--head LINES`, but a bare `-h` (or `gradient FILE -h`) shows help, the same as `--help`.

| Group | Options |
|---|---|
| Gradient | `--colors`, `--bgcolors`, `--rainbow`, `--hues`, `--repeat-scale`, `--highlight-word`, `--highlight-regex`, `--animate`, `--duration` |
| Layout | `-l`/`-c`/`-r` align the block, `-L`/`-C`/`-R`/`-F` justify text, `-w`/`-W` width, `-e` expand, `-d` padding, `-a BOX` panel, `-S` panel style, `--border-only`, `--title`, `--caption` |
| Content | `-s` style, `--no-markup`, `-j` emoji, `-y` hyperlinks, `-h`/`-t` head/tail, `-x` lexer, `--theme`, `-n` line numbers, `-g` guides |
| Output | `-o`/`--export-html`, `--export-svg`, `--pager`, `--force-terminal`, `-v`/`--version` |

Run `gradient --help` for the full list, or read the [options reference](https://maxludden.github.io/rich-gradient-cli/options/).

<!-- gradient-help:start -->
<details>
<summary><code>gradient --help</code></summary>

```text
             gradient 0.5.0

 Usage: gradient [OPTIONS] [PATH,TEXT,URL, or '-']

 Render text, files, URLs, or stdin with a rich-gradient gradient.

 RESOURCE is a file path, an http(s) URL, - for stdin, or literal text.
 The renderable is auto-detected from the file extension unless a flag such as
 --markdown is given.

╭─ Arguments ──────────────────────────────────────────────────────────────────────────────────────╮
│   resource      [PATH,TEXT,URL, or '-']  File, URL, '-' for stdin, or literal text.              │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Options ────────────────────────────────────────────────────────────────────────────────────────╮
│ --help          Show this message and exit.                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Renderable ─────────────────────────────────────────────────────────────────────────────────────╮
│ --print     -p        Print console markup as gradient text.                                     │
│ --rule      -u        Display a horizontal rule titled RESOURCE.                                 │
│ --json      -J        Display as JSON.                                                           │
│ --markdown  -m        Display as Markdown.                                                       │
│ --rst                 Display reStructuredText.                                                  │
│ --csv                 Display CSV/TSV as a table.                                                │
│ --ipynb               Display a Jupyter notebook.                                                │
│ --syntax              Syntax highlighting.                                                       │
│ --inspect             Inspect a Python object, e.g. 'str' or 'rich.console.Console'.             │
│                       Imports/evals RESOURCE: never pass untrusted text.                         │
│ --tree                Display a directory (or lines of text) as a tree.                          │
│ --columns             Lay out each line as a column cell.                                        │
│ --usage               Format --help/--version or man-page text, e.g. 'mytool --help | gradient   │
│                       --usage -'.                                                                │
│ --spectrum            Show the rich-gradient color spectrum.                                     │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Gradient ───────────────────────────────────────────────────────────────────────────────────────╮
│ --colors                 COLORS                    Comma-separated gradient colors (names, hex,  │
│                                                    CSS names).                                   │
│                                                    [env var: GRADIENT_COLORS]                    │
│ --bgcolors               COLORS                    Comma-separated background colors.            │
│ --rainbow                                          Use the rainbow spectrum (ignores --colors).  │
│ --hues                   INTEGER RANGE [2<=x<=17]  Number of spectrum hues for --rainbow / no    │
│                                                    colors (default 5), or for --spectrum         │
│                                                    (default all 17).                             │
│ --repeat-scale           FLOAT RANGE [x>=0.01]     How many times the gradient repeats across    │
│                                                    the output.                                   │
│ --highlight-word         WORD=STYLE                Style a word (repeatable).                    │
│ --highlight-regex        PATTERN=STYLE             Style regex matches (repeatable).             │
│ --animate                                          Animate the gradient (interactive terminals   │
│                                                    only).                                        │
│ --duration               FLOAT RANGE [x>=0.01]     Stop animating after this many seconds.       │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Layout ─────────────────────────────────────────────────────────────────────────────────────────╮
│ --left            -l                                        Align block to the left.             │
│ --right           -r                                        Align block to the right.            │
│ --center          -c                                        Align block to the center.           │
│ --text-left       -L                                        Justify text to the left.            │
│ --text-right      -R                                        Justify text to the right.           │
│ --text-center     -C                                        Justify text to the center.          │
│ --text-full       -F                                        Justify text to both edges.          │
│ --vertical-align                     [top|middle|bottom]    Vertically align the block.          │
│                                                             [default: middle]                    │
│ --width           -w                 SIZE [x>=1]            Fit output to SIZE characters.       │
│ --max-width       -W                 SIZE [x>=1]            Set maximum width to SIZE            │
│                                                             characters.                          │
│ --expand          -e  --no-expand                           Expand to full width (default:       │
│                                                             auto).                               │
│ --padding         -d                 TOP,RIGHT,BOTTOM,LEFT  Padding around output: 1, 2 or 4     │
│                                                             comma-separated integers (--usage    │
│                                                             and SVG exports default to 1,2).     │
│ --panel           -a                 BOX                    Wrap the output in a gradient panel: │
│                                                             ascii, ascii2, square, rounded,      │
│                                                             heavy, double, none.                 │
│ --panel-style     -S                 STYLE                  Panel border style.                  │
│ --border-only                                               With --panel, paint only the border  │
│                                                             with the gradient; the content keeps │
│                                                             its own colors.                      │
│ --title                              TEXT                   Panel (or table) title.              │
│ --caption                            TEXT                   Panel (or table) caption.            │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Content ────────────────────────────────────────────────────────────────────────────────────────╮
│ --style            -s                 STYLE                    Rich style applied to the text.   │
│ --markup               --no-markup                             Parse Rich console markup in      │
│                                                                text.                             │
│                                                                [default: markup]                 │
│ --emoji            -j                                          Enable emoji codes such as ✨.    │
│ --hyperlinks       -y                                          Render hyperlinks in Markdown.    │
│ --no-wrap                                                      Don't word wrap text or code.     │
│ --tab-size                            INTEGER RANGE [x>=1]     Tab width. [default: 4]           │
│ --head             -h                 LINES [x>=1]             Display the first LINES           │
│                                                                (--syntax, --csv, --ipynb;        │
│                                                                ignored elsewhere).               │
│ --tail             -t                 LINES [x>=1]             Display the last LINES (--syntax, │
│                                                                --csv, --ipynb; ignored           │
│                                                                elsewhere).                       │
│ --lexer            -x                 LEXER                    Pygments lexer for --syntax.      │
│ --theme                               THEME                    Pygments theme for code.          │
│                                                                [env var: RICH_THEME]             │
│                                                                [default: monokai]                │
│ --line-numbers     -n                                          Show line numbers.                │
│ --guides           -g                                          Show indentation guides.          │
│ --rule-style                          STYLE                    Style for --rule.                 │
│ --rule-char                           CHARACTER                Single character for --rule       │
│                                                                (overrides --thickness).          │
│ --thickness                           INTEGER RANGE [0<=x<=3]  Rule thickness, 0-3. [default: 2] │
│ --delimiter                           CHAR                     CSV delimiter (default:           │
│                                                                auto-detect).                     │
│ --no-header                                                    Treat the first CSV row as data.  │
│ --max-depth                           INTEGER RANGE [x>=1]     Directory depth for --tree.       │
│                                                                [default: 2]                      │
│ --spectrum-output                     [table|names|hex|csv]    Format for --spectrum.            │
│                                                                [default: table]                  │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Output ─────────────────────────────────────────────────────────────────────────────────────────╮
│ --export-html     -o      PATH                     Write HTML to PATH.                           │
│ --export-svg              PATH                     Write SVG to PATH.                            │
│ --pager                                            Display in an interactive pager.              │
│ --force-terminal                                   Keep ANSI codes when not writing to a         │
│                                                    terminal.                                     │
│ --telemetry               [enable|disable|status]  Manage opt-in anonymous usage telemetry, then │
│                                                    exit.                                         │
│ --version         -v                               Print version and exit.                       │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
                                                      https://maxludden.github.io/rich-gradient-cli/
```

</details>
<!-- gradient-help:end -->

### Upgrading from 0.3

Versions up to 0.3 used subcommands (`gradient print`, `gradient panel`, `gradient view`, ...). These are now flags on the single `gradient` command. The [CHANGELOG](https://github.com/maxludden/rich-gradient-cli/blob/master/CHANGELOG.md) maps each old subcommand to its new flag.

### Telemetry

Anonymous usage telemetry is **off by default**. Use `gradient --telemetry enable|disable|status` to manage it. Events are sent only if telemetry is enabled *and* `AMPLITUDE_API_KEY` is set. Each event is a `Command Run` with the render mode and a random install ID, sent after a command succeeds.

## Documentation

The full documentation is at **[maxludden.github.io/rich-gradient-cli](https://maxludden.github.io/rich-gradient-cli)**.

To preview it locally with [Zensical](https://zensical.org):

```bash
uv pip install -e ".[docs]"
zensical serve
```

<div align="center">
  <a href="https://github.com/maxludden/maxludden" style="text-decoration:none; color:inherit;">
      <p>Designed by Max Ludden</p>
  </a>
  <br />
  <a href="https://github.com/maxludden/maxludden" style="text-decoration:none; color:inherit;">
    <img
      src="https://raw.githubusercontent.com/maxludden/rich-gradient-cli/master/docs/img/MaxLogo.svg"
      alt="Max Ludden's Logo"
      width="20%"
    />
  </a>
</div>
