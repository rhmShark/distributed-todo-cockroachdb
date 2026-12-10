param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("node1", "node2", "node3")]
    [string]$Node
)

docker start $Node
Start-Sleep -Seconds 10

# Ask a node that is still running
$other = @("node1", "node2", "node3") | Where-Object { $_ -ne $Node } | Select-Object -First 1

Write-Host "`nCluster status:"
docker exec $other ./cockroach node status --insecure --host="${other}:26257"

Write-Host "`nQuery through HAProxy:"
docker exec $other ./cockroach sql --insecure --host=haproxy:26257 -e "SHOW node_id;"