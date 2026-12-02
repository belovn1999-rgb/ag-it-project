cd /home/zrok/app/platform
run() { for i in 1 2 3 4 5; do M="$1" SID="$2" timeout 180 php8.4 artisan tinker --execute='require "/tmp/zrok-speed-1201.php";' < /dev/null 2>&1 | grep -E "^RES|^ERR" | sed "s/^/$i|/"; done; }
for s in 82 84 13; do
  run "GET /dealers/$s?analiza=1" $s
  run "Analysis:sortBy:price" $s
  run "Analysis:showMore" $s
  run "GET /dealers/$s/analysis/pdf" $s
done
php8.4 artisan tinker --execute='require "/tmp/zrok-c-1202.php";' < /dev/null 2>&1 | grep -E "^C|^ERR"
