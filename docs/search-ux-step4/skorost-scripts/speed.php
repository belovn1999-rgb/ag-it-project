<?php
// Замер скорости «Поиска дилеры» — только чтение: транзакция с откатом, очереди/почта/уведомления — пустышки.
use Illuminate\Support\Facades\{DB, Bus, Queue, Mail, Notification, Auth};
$mode = getenv('M'); $sid = (int) getenv('SID'); $uid = (int) (getenv('UID') ?: 2);
Bus::fake(); Queue::fake(); Mail::fake(); Notification::fake();
$q = 0; DB::listen(function () use (&$q) { $q++; });
DB::beginTransaction();
try {
  $u = App\Models\User::find($uid); Auth::login($u);
  if (str_starts_with($mode, 'GET ')) {
    $url = substr($mode, 4);
    $req = Illuminate\Http\Request::create($url, 'GET');
    $k = app(Illuminate\Contracts\Http\Kernel::class);
    $q = 0; $t = microtime(true);
    $res = $k->handle($req);
    $ms = (microtime(true) - $t) * 1000;
    $body = (string) $res->getContent();
    printf("RES|%s|%d|%d|%.0f|%d|%d\n", $url, $res->getStatusCode(), $q, $ms, strlen($body), strlen(gzencode($body, 6)));
  } else {
    // Нажатие Livewire: [класс, параметры, метод, аргументы]
    $s = App\Models\PortalSearch::find($sid);
    [$cls, $call, $arg] = explode(':', $mode) + [null, null, null];
    $params = ['portalSearch' => $s];
    if ($cls === 'Analysis') $params += ['embedded' => true, 'workspace' => true];
    $fq = 'App\\Livewire\\Dealers\\'.$cls;
    $tc = Livewire\Livewire::actingAs($u)->test($fq, $cls === 'Index' ? [] : $params);
    $q = 0; $t = microtime(true);
    $arg !== null && $arg !== '' ? $tc->call($call, $arg) : $tc->call($call);
    $ms = (microtime(true) - $t) * 1000;
    $html = $tc->html();
    printf("RES|%s|%d|%d|%.0f|%d|%d\n", $mode.'#'.$sid, 200, $q, $ms, strlen($html), strlen(gzencode($html, 6)));
  }
} catch (Throwable $e) { echo "ERR|$mode|", get_class($e), ': ', substr($e->getMessage(), 0, 200), "\n"; }
finally { DB::rollBack(); }
