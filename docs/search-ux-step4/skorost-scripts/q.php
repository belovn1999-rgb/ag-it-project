<?php
use Illuminate\Support\Facades\{DB, Bus, Queue, Mail, Notification, Auth};
Bus::fake(); Queue::fake(); Mail::fake(); Notification::fake();
$sql = []; DB::listen(function ($e) use (&$sql) { $s = preg_replace('/\d+/', 'N', $e->sql); $sql[$s] = ($sql[$s] ?? 0) + 1; });
DB::beginTransaction();
try { Auth::login(App\Models\User::find(2)); $sql = [];
  app(Illuminate\Contracts\Http\Kernel::class)->handle(Illuminate\Http\Request::create(getenv('U'), 'GET'));
  arsort($sql); foreach (array_slice($sql, 0, 12, true) as $s => $n) echo "Q|$n|", substr($s, 0, 170), "\n";
} finally { DB::rollBack(); }
