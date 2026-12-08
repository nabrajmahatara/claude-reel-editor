cd "${PROJECT_DIR:-.}"  # run from your project folder, or set PROJECT_DIR
for f in references/*.mp4 rea-videos/*.mp4; do
  n=$(basename "$f" .mp4); n=${n%_v3}; n=${n#snaptik_}
  ffmpeg -y -loglevel error -i "$f" -vf "fps=2,scale=200:-2,drawtext=fontfile=references/analysis/font.ttf:text='%{pts\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=8x4" -q:v 3 "references/analysis/_sheets/${n}_%02d.jpg"
done
