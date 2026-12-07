param(
    [string]$TargetHost = "http://localhost:8000"
)

$scenarios = @(
    @{ Users = 1; RunTime = "2m" },
    @{ Users = 10; RunTime = "3m" },
    @{ Users = 25; RunTime = "3m" },
    @{ Users = 50; RunTime = "5m" },
    @{ Users = 100; RunTime = "5m" }
)

New-Item -ItemType Directory -Force -Path "performance/results" | Out-Null

foreach ($s in $scenarios) {
    $u = $s.Users
    $t = $s.RunTime
    Write-Host "Running Locust: $u users for $t against $TargetHost..."
    locust -f performance/locustfile.py --headless -u $u -r ([Math]::Min($u, 10)) -t $t --host $TargetHost --csv "performance/results/load_${u}u"
}
