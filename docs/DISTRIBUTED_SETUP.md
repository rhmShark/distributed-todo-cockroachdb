# Distributed Setup

## Cluster
Docker Compose (`infrastructure/docker-compose.yml`) runs three CockroachDB v23.1.11 nodes on one network.
The `cluster-init` service initializes the cluster once.

| Service | SQL port (host) | Admin UI |
|---|---|---|
| node1 | 26257 | http://localhost:8080 |
| node2 | 26258 | http://localhost:8081 |
| node3 | 26259 | http://localhost:8082 |
| HAProxy | 26260 | http://localhost:8404/stats |

## Load balancing
HAProxy distributes SQL connections in round-robin order and checks each node with `/health?ready=1`.
Clients should connect through HAProxy (port 26260), not directly to a node.

## Fault tolerance
With the default replication factor of 3, a range stays available while 2 of its 3 replicas are alive.
One node can fail; if two nodes fail, quorum is lost.

## Failover scripts
    powershell -ExecutionPolicy Bypass -File infrastructure/scripts/stop-node.ps1 node2
    powershell -ExecutionPolicy Bypass -File infrastructure/scripts/start-node.ps1 node2

## Limitations
The cluster runs in insecure mode and all nodes share one machine, so this is a demo setup.