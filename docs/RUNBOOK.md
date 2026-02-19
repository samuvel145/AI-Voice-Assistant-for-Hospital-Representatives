# Operations Runbook - Sarah (Hospital AI Assistant)

This runbook is intended for DevOps engineers and the 24/7 support team responsible for maintaining Sarah in a production environment.

## 1. Deployment Procedures

### Initial Deployment
1. Ensure `.env.production` is populated with valid Sarvam and Twilio credentials.
2. Run `./scripts/deploy_production.sh` for Docker Compose or apply manifests in `/k8s`.
3. Verify `/health` returns `200 OK`.

### Update & Rollback
- **Updates**: Push new image to registry and update K8s deployment.
- **Rollback**: 
  ```bash
  kubectl rollout undo deployment/hospital-ai-api
  ```

### Zero-Downtime Strategy
- Use Kubernetes `RollingUpdate` with `maxUnavailable: 25%`.
- Ensure Readiness probes are correctly configured to prevent traffic to uninitialized pods.

---

## 2. Monitoring and Alerts

### Critical Metrics
- **CPU/Memory**: Alert if sustained > 85%.
- **Active Calls**: Track `hospital_active_calls`.
- **Latency**: Alert if average AI response time > 3s.
- **Error Rates**: Alert if any 5xx spikes > 2% of traffic.

### Escalation Path
1. **L1 Support**: Handle common troubleshooting (e.g., webhook misconfiguration).
2. **DevOps**: Handle infrastructure issues (e.g., pod crashes, Redis failure).
3. **Core AI Team**: Handle Sarvam API integration issues.

---

## 3. Incident Response

| Incident | Action |
|----------|--------|
| **Sarvam API Down** | Circuit breaker opens automatically. Sarah informs user of "technical difficulties". Monitor Sarvam Status Page. |
| **Twilio Disruption** | Check Twilio Status. Redirect calls to a backup physical number if needed. |
| **High WebSocket Fluctuations** | Check NGINX sticky session health. Ensure Redis is reachable for session sync. |
| **Audio Quality Degradation** | Investigate network jitter. Check if pods are being throttled by HPA limitations. |

---

## 4. Common Troubleshooting

### Call Not Connecting
- **Check**: Twilio Webhook URL configuration.
- **Check**: API accessibility (is the firewall blocking Twilio?).
- **Check**: SSL certificate validity (Twilio rejects invalid certs).

### Poor Audio Quality / Lag
- **Check**: Pod resource limits. Are we hitting CPU caps?
- **Check**: Sarvam STT/TTS latency in Prometheus.

### Session Not Found
- **Symptoms**: WebSocket connects but immediately closes.
- **Fix**: Verify Redis sync. Check if the call SID exists in the Redis keyspace.

---

## 5. Maintenance Procedures

### Log Management
- Logs are rotated automatically by the Docker logging driver.
- Component logs (`/app/logs`) should be monitored via ELK or Grafana Loki.

### Session Cleanup
- The application automatically cleans up stale sessions (30m TTL in Redis).

### Certificate Renewal
- Handled automatically by `cert-manager` using Let's Encrypt. Verify every 60 days.

---

## 6. Disaster Recovery

- **RTO (Recovery Time Objective)**: < 15 minutes.
- **RPO (Recovery Point Objective)**: < 5 minutes (via Redis persistence).
- **Backups**: `data/doctors.json` should be version controlled. Redis AOF should be enabled for persistence.

---

## 7. 24/7 Support Guide

**Quick Troubleshooting Checklist**:
1. Is `/health` green?
2. Are Prometheus metrics showing 5xx errors?
3. Can the Sarvam API be reached from the terminal?
   ```bash
   curl -H "api-subscription-key: <key>" https://api.sarvam.ai/v1/stt/status
   ```
4. Are there any "Capacity Reached" logs in the last 5 minutes?
