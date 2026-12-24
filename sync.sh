#!/usr/bin/env bash

# ./sync.sh "./*.py" pi@192.168.0.1 "~/Documents/wakey" "python3 wakey.py"

# Args
src="$1"
remote="$2"
dest="$3"
extra_command="$4"

bold=$(tput bold)
plain=$(tput sgr0)

echo "${bold}sync -> $dest on $remote $plain"

# Write one big command to run over SSH
c="echo && echo 'successful ssh' && echo"
c="$c && echo '${bold}writing $plain'"
c="$c && cd $dest"
for f in $src; do
  echo "    $f"
  contents=$(cat $f) # read local file contents
  encoded=$(printf '%s' "$contents" | base64 -w 0) # encode file contents to avoid dealing with quotes and special characters
  c="$c && echo '$encoded' | base64 --decode > ./$f && echo '    $f'" # pass file contents to remote
done

# Show optional extra command and then execute it
c="$c && echo && pwd | sed -e s/^/'${bold}$remote:'/g | sed -e s/$/' \$$plain $extra_command'/g" # awkward string concatenation strategy because pwd needs to run on remote
c="$c && ${extra_command:-'echo'}" # run extra command or just echo

# Run this big command over SSH
ssh -tt $remote "$c"
