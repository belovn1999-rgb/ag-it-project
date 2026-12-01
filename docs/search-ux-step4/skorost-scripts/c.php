<?php
use Illuminate\Support\Facades\{DB, Bus, Queue, Mail, Notification};
Bus::fake(); Queue::fake(); Mail::fake(); Notification::fake();
DB::beginTransaction();
try {
  $u = App\Models\User::find(2);
  foreach ([82, 84, 13, 38] as $id) {
    $s = App\Models\PortalSearch::find($id); if (! $s) { echo "C|$id|нет\n"; continue; }
    $r = [];
    for ($i = 0; $i < 3; $i++) { $t = microtime(true); $s->monitoringReport($u); $r[] = sprintf('%.3f', microtime(true) - $t); }
    $a = [];
    for ($i = 0; $i < 3; $i++) { $s2 = App\Models\PortalSearch::find($id); $t = microtime(true); App\Portals\Analysis\SearchAnalysis::of($s2, 'PLN'); $a[] = sprintf('%.3f', microtime(true) - $t); }
    $n = $s->latestReads()->sum(fn ($r) => $r->seenListings()->count());
    echo "C|$id|mon ", implode(' / ', $r), "|analysis ", implode(' / ', $a), "|listings $n\n";
  }
} catch (Throwable $e) { echo 'ERR ', $e->getMessage(), "\n"; } finally { DB::rollBack(); }
