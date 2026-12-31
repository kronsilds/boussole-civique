# Monitoring mémoire VPS Atlas

Service autonome systemd, sans dépendance ni serveur web supplémentaire. Échantillon toutes les 60 s ; CSV privés en UTC, 30 jours environ de rétention, dans /var/lib/atlas-memory-monitor/. Colonnes RAM disponible (MemAvailable, pas seulement free), swap, compteurs cgroup du service Atlas, pic, limite, événements max/oom/oom_kill, état du service. NA = compteur indisponible. Alerte de seuil locale : avertissement à <15 % RAM disponible ou >=90 % limite du service ; critique à <10 %, >=97 % limite ou service non actif. Les compteurs OOM sont cumulatifs dans la vie du cgroup et peuvent repartir à zéro au redémarrage : comparer les différences, non les valeurs seules. Les compteurs de swap sont en pages cumulées depuis le boot. Pas de modification de la limite mémoire, pas de swap ajouté, pas de redémarrage de l'Atlas.

Installation (root, vérifier l'absence de fichiers existants avant installation) :
```sh
install -m 755 atlas-memory-monitor /usr/local/libexec/atlas-memory-monitor
install -m 644 atlas-memory-monitor.service atlas-memory-monitor.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/atlas-memory-monitor.{service,timer}
systemctl daemon-reload
systemctl start atlas-memory-monitor.service
systemctl enable --now atlas-memory-monitor.timer
```

Consultation depuis le PC :
```powershell
ssh atlas 'tail -20 /var/lib/atlas-memory-monitor/$(date -u +%F).csv'
ssh atlas 'systemctl status atlas-memory-monitor.timer --no-pager'
ssh atlas 'journalctl -u atlas-memory-monitor.service --since today --no-pager'
```

Arrêt réversible (conserve fichiers et historique) : `systemctl disable --now atlas-memory-monitor.timer`. Aucun accès public au journal ni port ouvert.
