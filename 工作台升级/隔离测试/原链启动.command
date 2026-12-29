#!/bin/zsh -f
set -eu
here="${0:A:h:h}"
[[ "$here" == "/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/工作台升级" && ! -L "$0" && ! -L "$here/程序" && ! -L "$here/个人草稿" ]] || exit 2
cd -P "$here"
entry=("$here/../运行依赖/调度环境/bin/python" -I -B "$here/隔离测试/线程复现.py")
[[ "$#" == 2 && "$1" == '隔离验证' ]] || exit 2
exec /usr/bin/env -i PATH=/usr/bin:/bin LANG=zh_CN.UTF-8 HOME="$HOME" "候选验证编号=$2" "${entry[@]}" 隔离验证
