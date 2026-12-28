#!/bin/sh
# Installe un paquet sur le VPS (root) : verifie les empreintes, remplace les fichiers, redemarre, revient en arriere si le
# service ne repond pas. Les contributions, signalements, relectures et totaux d'audience de donnees/ ne sont jamais touches.
set -eu

ARCHIVE=${1:?Usage : boussole-installer paquet.tgz}
RACINE=/srv/boussole
SERVICE=boussole-constellation
ESSENTIELS="serveur_constellation_2027.py contributions_2027.py relecture_site_2027.py pages_candidats_2027.py recherche_semantique_2027.py mesure_2027.py programmes_site_2027.py web/constellation_2027.html donnees/donnees_interface_2027.json"

ARRIVEE=$(mktemp -d "$RACINE/.arrivee.XXXXXX")
PRECEDENT=$(mktemp -d "$RACINE/.precedent.XXXXXX")
trap 'rm -rf "$ARRIVEE" "$PRECEDENT"' EXIT

tar -xzf "$ARCHIVE" -C "$ARRIVEE" --no-same-owner --warning=no-timestamp
(cd "$ARRIVEE" && sha256sum --check --quiet --strict SHA256SUMS)

# La liste des fichiers vient des empreintes verifiees du paquet : ajouter un fichier au paquet suffit a le publier.
FICHIERS=$(cut -d' ' -f3- "$ARRIVEE/SHA256SUMS")
for f in $FICHIERS; do
  case "$f" in
    /*|*..*|donnees/contributions_2027.json|donnees/signalements_2027.json|donnees/relectures/*|donnees/mesure_2027.json)
      echo "Fichier refuse dans le paquet : $f" >&2; exit 2 ;;
  esac
done
for f in $ESSENTIELS; do
  case " $(echo $FICHIERS) " in *" $f "*) ;; *) echo "Paquet incomplet : $f" >&2; exit 2 ;; esac
done

repond() {
  /usr/local/bin/boussole-python - <<'FIN'
import time, urllib.request
for _ in range(30):
    try:
        urllib.request.urlopen("http://127.0.0.1:8000/web/constellation_2027.html", timeout=3).read()
        raise SystemExit(0)
    except OSError:
        time.sleep(1)
raise SystemExit(1)
FIN
}

for f in $FICHIERS; do
  [ -f "$ARRIVEE/$f" ] || { echo "Paquet incomplet : $f" >&2; exit 2; }
  if [ -f "$RACINE/$f" ]; then
    mkdir -p "$PRECEDENT/$(dirname "$f")"
    cp -p "$RACINE/$f" "$PRECEDENT/$f"
  fi
done

for f in $FICHIERS; do
  chown root:root "$ARRIVEE/$f"
  chmod 644 "$ARRIVEE/$f"
  mkdir -p "$RACINE/$(dirname "$f")"
  mv -f "$ARRIVEE/$f" "$RACINE/$f"
done

systemctl restart "$SERVICE"
if repond; then
  echo "Paquet installe, service en ligne."
  exit 0
fi

echo "Le service ne repond pas : retour a la version precedente." >&2
for f in $FICHIERS; do
  if [ -f "$PRECEDENT/$f" ]; then mv -f "$PRECEDENT/$f" "$RACINE/$f"; fi
done
systemctl restart "$SERVICE" || true
exit 1
