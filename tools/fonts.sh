#!/bin/bash
# tools/fonts.sh <fontdir>   subset the open-licensed faces to what the page says
F=$1; O=assets/fonts; mkdir -p $O; P="uv run --no-project --with fonttools --with brotli pyftsubset --name-IDs=0,13,14"
LAT="U+0020-007E,U+00A0,U+00A3,U+00B7,U+00D7,U+00E0-00FC,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2026,U+2192"
$P $F/besley.ttf --unicodes="$LAT" --flavor=woff2 --layout-features='*' --output-file=$O/text.woff2
uv run --no-project --with fonttools fonttools varLib.instancer $F/chironsung.ttf wght=900 -o /tmp/sung900.ttf -q; $P /tmp/sung900.ttf --text="推睇搬遮聞換嗌補抹望完輕靜聲有四秒之後先見街冰室諗吓雨停咗喇人排緊隊你熄爐未？" --flavor=woff2 --output-file=$O/sung.woff2
$P $F/reenie.ttf --unicodes="$LAT" --flavor=woff2 --output-file=$O/pen.woff2
$P $F/iansui.ttf --text="推睇搬遮聞換嗌補抹電車嚟喇四秒後空貓箱真假過去停雨排隊火" --flavor=woff2 --output-file=$O/penzh.woff2
ls -la $O
