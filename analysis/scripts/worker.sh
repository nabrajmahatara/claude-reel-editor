cd "${PROJECT_DIR:-.}"  # run from your project folder, or set PROJECT_DIR
for f in references/*.mp4 rea-videos/*.mp4; do
  n=$(basename "$f" .mp4); n=${n%_v3}; n=${n#snaptik_}
  [ -f "references/analysis/$n/breakdown.json" ] && continue
  mkdir "references/analysis/$n.lock" 2>/dev/null || continue
  echo "=== w$1 $n $(date +%T)"
  .venv/Scripts/rea-video --lang en decompose "$f" -o "references/analysis/$n" 2>&1 | tail -2
done
echo "W$1 DONE"
