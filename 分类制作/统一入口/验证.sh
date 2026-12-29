#!/bin/zsh -f
set -eu
(( $# == 0 )) || { print -u2 -- '复测不接受生产参数。' ; exit 2; }
exec /bin/zsh -f "${0:A:h:h}/调度核验/复测.command"
