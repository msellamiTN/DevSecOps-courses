# 03 — Environnement de laboratoire (Vagrant + Hyper-V)

Deux VM Ubuntu 24.04 par participant, sous **Hyper-V**, avec des **adresses IP dynamiques** :

| VM | Nom | Ressources | Rôle | Démarrée |
|---|---|---|---|---|
| `mylab-cicd` | `cicd.mylab` | 16 Go, 4 vCPU | Docker, JDK 17, services CI en conteneurs | dès l'atelier 00 |
| `mylab-k8s` | `k8s.mylab` | 8 Go, 2 vCPU | cluster kubeadm mono-nœud, Argo CD, Biblio | à partir de l'atelier 09 |

## Principes

1. **`vagrant up` ne prépare que la base** : paquets système, outils réseau du laboratoire, copie des scripts dans `~/formation`. Il n'installe **aucun** service de formation.
2. **Chaque outil est installé pendant son atelier**, par une commande explicite : `~/formation/scripts/installer.sh <composant>`.
3. **Seuls les services de l'atelier courant tournent** : `~/formation/scripts/services.sh <atelier>` démarre ce qu'il faut et arrête le reste.
4. **Les noms `cicd.mylab` et `k8s.mylab` sont résolus dans les deux VM** (et sous Windows) grâce à `reseau/synchroniser-hosts.ps1`. Ce script est lancé automatiquement après chaque `vagrant up`, `reload` et `resume`.
5. **Les versions sont figées**, vérifiées et testées : voir [docs/architecture.md](docs/architecture.md).

## Contenu

| Répertoire | Contenu | Exécuté où, et quand |
|---|---|---|
| `vagrant/` | `Vagrantfile` Hyper-V, `provision/00-base.sh` | 🪟 Windows : `vagrant up` |
| `reseau/` | `synchroniser-hosts.ps1` (hôte : hosts de Windows **et** des VM, par SSH) ; `mettre-a-jour-hosts-windows.ps1` (hôte : hosts de Windows seul, sans SSH ; options `-Surveiller`, `-InstallerTache`) ; `mylab-ip`, `mylab-hosts`, `mylab-verifier` (copiés dans `/usr/local/sbin` des VM) | automatiquement après `vagrant up`, ou à la main |
| `scripts/` | `installer.sh`, `services.sh`, `verifier.sh`, `cluster.sh`, `preparer.sh`, `initialiser-env.sh`, `gitea.sh`, `reprise.sh`, `nettoyer.sh`, `mesurer.sh` | 🐧 dans les VM, pendant les ateliers |
| `docker/` | `compose.yaml` (un profil par service), `.env.exemple`, image Jenkins (`Dockerfile`, `plugins.txt`, `casc/`), `artifactory/depots-maven.yml` | 🐧 VM `cicd`, via `installer.sh` et `services.sh` |
| `docs/` | [installation](docs/installation.md), [architecture et versions](docs/architecture.md), [dépannage](docs/depannage.md) | — |

## Démarrage rapide

```powershell
# 🪟 PowerShell ADMINISTRATEUR (exigé par Hyper-V)
Copy-Item -Recurse "<formation>\03-environnement" C:\formation-cicd\environnement   # hors Google Drive / OneDrive
cd C:\formation-cicd\environnement\vagrant
vagrant up cicd --provider=hyperv   # base de la VM + synchronisation des noms
vagrant ssh cicd
```

```bash
# 🐧 VM cicd, atelier 00
sudo ~/formation/scripts/installer.sh socle      # Docker, JDK 17 ; puis exit et vagrant ssh cicd
mylab-verifier                                   # résolution et connectivité
```
