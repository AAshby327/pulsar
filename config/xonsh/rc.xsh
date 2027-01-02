# # Set $SHELL for ratty
if $PULSAR_PLATFORM == 'win-x86_64':
    $SHELL = p'$PULSAR_VENV_DIR' / 'Scripts/xonsh.exe'
else:
    $SHELL = p'$PULSAR_VENV_DIR' / 'bin/xonsh'

# # Move to spell book activate function when implemented
$ZELLIJ_CONFIG_DIR = p'$PULSAR_CONFIG_DIR' / 'zellij/'

# Xonsh settings
xontrib load coreutils
$XONSH_SHOW_TRACEBACK = True

# # Tokyo night theme
# # Code modified from https://github.com/zenorocha/dracula-theme
# from pygments.style import Style
# from pygments.token import (
#     Keyword,
#     Name,
#     Comment,
#     String,
#     Error,
#     Literal,
#     Number,
#     Operator,
#     Other,
#     Punctuation,
#     Text,
#     Generic,
#     Whitespace,
# )
# from xonsh.pyghooks import register_custom_pygments_style
# from xonsh.ansi_colors import register_custom_ansi_style


# BG_COLOR = '#1a1b26'
# FG_COLOR = '#c0caf5'
# COMMENT = '#565f89'
# OUTPUT = '#a9b1d6'

# ANSI_COLORS = {
#     'BLACK': '#15161e',
#     'BLUE': '#7aa2f7',
#     'CYAN': '#7dcfff',
#     'GREEN': '#9ece6a',
#     'PURPLE': '#bb9af7',
#     'RED': '#f7768e',
#     'WHITE': '#a9b1d6',
#     'YELLOW': '#e0af68',
#     'INTENSE_BLUE': '#8db0ff',
#     'INTENSE_CYAN': '#a4daff',
#     'INTENSE_GREEN': '#9fe044',
#     'INTENSE_PURPLE': '#c7a9ff',
#     'INTENSE_RED': '#ff899d',
#     'INTENSE_WHITE': '#c0caf5',
#     'INTENSE_YELLOW': '#faba4a',
# }


# Add to ~/.xonshrc
$XONSH_STYLE_OVERRIDES.update({
    # 1. Normal (standard 8) named colors
    "Token.Color.BLACK":   "#15161e",
    "Token.Color.RED":     "#f7768e",
    "Token.Color.GREEN":   "#9ece6a",
    "Token.Color.YELLOW":  "#e0af68",
    "Token.Color.BLUE":    "#7aa2f7",
    "Token.Color.PURPLE":  "#bb9af7",
    "Token.Color.CYAN":    "#7dcfff",
    "Token.Color.WHITE":   "#a9b1d6",

    # 2. Bold normal variants
    "Token.Color.BOLD_BLACK":   "bold #15161e",
    "Token.Color.BOLD_RED":     "bold #f7768e",
    "Token.Color.BOLD_GREEN":   "bold #9ece6a",
    "Token.Color.BOLD_YELLOW":  "bold #e0af68",
    "Token.Color.BOLD_BLUE":    "bold #7aa2f7",
    "Token.Color.BOLD_PURPLE":  "bold #bb9af7",
    "Token.Color.BOLD_CYAN":    "bold #7dcfff",
    "Token.Color.BOLD_WHITE":   "bold #a9b1d6",

    # 3. Intense named colors
    "Token.Color.INTENSE_BLACK":   "#414868",
    "Token.Color.INTENSE_RED":     "#f7768e",
    "Token.Color.INTENSE_GREEN":   "#9ece6a",
    "Token.Color.INTENSE_YELLOW":  "#e0af68",
    "Token.Color.INTENSE_BLUE":    "#7aa2f7",
    "Token.Color.INTENSE_PURPLE":  "#bb9af7",
    "Token.Color.INTENSE_CYAN":    "#7dcfff",
    "Token.Color.INTENSE_WHITE":   "#c0caf5",

    # 4. Bold intense variants
    "Token.Color.BOLD_INTENSE_BLACK":   "bold #414868",
    "Token.Color.BOLD_INTENSE_RED":     "bold #f7768e",
    "Token.Color.BOLD_INTENSE_GREEN":   "bold #9ece6a",
    "Token.Color.BOLD_INTENSE_YELLOW":  "bold #e0af68",
    "Token.Color.BOLD_INTENSE_BLUE":    "bold #7aa2f7",
    "Token.Color.BOLD_INTENSE_PURPLE":  "bold #bb9af7",
    "Token.Color.BOLD_INTENSE_CYAN":    "bold #7dcfff",
    "Token.Color.BOLD_INTENSE_WHITE":   "bold #c0caf5",

    # 5. Core syntax highlighting & UI tokens
    "Token.Text":                       "#c0caf5",
    "Token.Keyword":                    "bold #bb9af7",
    "Token.Name.Builtin":               "#7aa2f7",
    "Token.Name.Function":              "#7aa2f7",
    "Token.Name.Variable":              "#c0caf5",
    "Token.Literal.String":             "#9ece6a",
    "Token.Literal.Number":             "#ff9e64",
    "Token.Operator":                   "#89ddff",
    "Token.Comment":                    "italic #565f89",
    "Token.Error":                      "#f7768e",
    "Token.Generic.Error":              "#f7768e",
    "Token.Generic.Prompt":             "bold #7aa2f7",

    # 6. Tab-completion menu
    "Token.Menu.Completions.Completion":         "bg:#1f2335 #c0caf5",
    "Token.Menu.Completions.Completion.Current": "bg:#3b4261 bold #7aa2f7",
    "Token.Menu.Completions.Meta":               "bg:#1f2335 #565f89",
    "Token.Menu.Completions.Meta.Current":       "bg:#3b4261 #c0caf5",

    # 7. Traceback headers, file/line labels, and exception names
    "Token.Generic.Traceback": "#bb9af7",
    "Token.Generic.Output":    "#a9b1d6",
    "Token.Name.Exception":    "bold #f7768e",
    "Token.Name.Namespace":    "bold #7aa2f7",
    "Token.Name.Class":        "bold #e0af68",
})


import pulsar.cli as cli
import pulsar.xonsh_utils as xonsh_utils

xonsh_utils.register_typer(cli.app, 'pulsar')
xonsh_utils.register_typer(cli.app, 'psr')