S=/tmp/claude-0/s/571407015101/scratchpad/harness
for f in $(cd $S/dev && find skills/structured-gist/benchmarks/renderings -name kg.json | sort) $(cd $S/dev && ls skills/structured-gist/tests/fixtures/kg/*.json); do
 for l in skim standard deep; do
  for t in dev merge; do timeout 20 python3 $S/$t/skills/structured-gist/scripts/kg_render.py $S/dev/$f --level $l >$S/o.$t 2>$S/e.$t; echo $? >$S/r.$t; done
  if cmp -s o.dev o.merge && cmp -s e.dev e.merge && cmp -s r.dev r.merge; then echo "SAME rc$(cat r.dev) $l $(echo $f | sed 's|.*renderings/||;s|.*fixtures/||')"; else echo "DIFF $l $(echo $f | sed 's|.*renderings/||;s|.*fixtures/||') | dev rc$(cat r.dev) $(head -c 160 e.dev) | new rc$(cat r.merge) $(head -c 260 e.merge)"; fi
 done; done
