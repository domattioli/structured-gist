cd /tmp/claude-0/s/571407015101/scratchpad/claims/qr/a
for g in "base attr scope4" "head echo cov5" "exc unlessonly scope3"; do for v in $g; do python3 variants.py $v > v_$v.txt 2>&1 & done; wait; done; cut -c1-260 v_*.txt
