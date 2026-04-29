$ErrorActionPreference = "Stop"

$API_BASE = $env:API_BASE
if (-not $API_BASE) { $API_BASE = "http://localhost:8000" }

Write-Host "Health..."
Invoke-RestMethod "$API_BASE/api/health" | ConvertTo-Json -Depth 5

Write-Host "Templates..."
Invoke-RestMethod "$API_BASE/api/templates" | Select-Object -First 3 | ConvertTo-Json -Depth 5

Write-Host "Create task..."
$body = @{ title = "smoke"; goal = "请输出一个最小总结" } | ConvertTo-Json
Invoke-RestMethod "$API_BASE/api/tasks" -Method Post -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 5
