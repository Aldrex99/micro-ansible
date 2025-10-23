# 🚀 Homemade Ansible

Un outil d'automatisation minimaliste inspiré d'Ansible pour exécuter des tâches sur des serveurs distants via SSH.

## 📋 Description

Ce projet est une implémentation simplifiée d'Ansible qui permet d'automatiser des tâches d'administration système sur plusieurs serveurs via SSH. Il supporte plusieurs modules pour gérer les paquets, les services, les fichiers et les configurations système.

## ✨ Fonctionnalités

### Modules supportés

- **`command`** : Exécution de commandes shell personnalisées
- **`apt`** : Gestion des paquets Debian/Ubuntu (installation/suppression)
- **`sysctl`** : Configuration des paramètres du noyau Linux
- **`service`** : Gestion des services systemd (démarrage/arrêt/redémarrage)
- **`copy`** : Copie de fichiers locaux vers les serveurs distants

### Caractéristiques

✅ Support de l'authentification par mot de passe ou clé SSH  
✅ Exécution de commandes avec sudo  
✅ Gestion de plusieurs hôtes via un fichier d'inventaire  
✅ Format YAML pour les tâches et l'inventaire  
✅ Logging détaillé avec résumé d'exécution  
✅ Sauvegarde automatique des fichiers (option backup)

## 📦 Installation

### Prérequis

- Python 3.8 ou supérieur
- Accès SSH aux serveurs cibles

### Installation des dépendances

```bash
# Créer un environnement virtuel (recommandé)
python -m venv homeAnsible

# Activer l'environnement virtuel
# Windows PowerShell
.\homeAnsible\Scripts\Activate.ps1

# Linux/macOS
source homeAnsible/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

## 🚀 Utilisation

### Configuration de l'inventaire

Créez un fichier `inventory.yml` définissant vos serveurs :

```yaml
hosts:
  webserver:
    ssh_address: 192.168.1.100
    ssh_port: 22
    identifier:
      ssh_user: admin
      ssh_password: your_password # ou utilisez ssh_key_file
      # ssh_key_file: ~/.ssh/id_rsa
      sudo_password: your_sudo_password

  database:
    ssh_address: 192.168.1.101
    ssh_port: 22
    identifier:
      ssh_user: admin
      ssh_key_file: ~/.ssh/id_rsa
      sudo_password: your_sudo_password
```

> ⚠️ **Sécurité** : Ne commitez jamais vos fichiers d'inventaire contenant des mots de passe ! Utilisez `inventory.yml.example` comme template.

### Définition des tâches

Créez un fichier `todos.yml` avec vos tâches :

```yaml
- module: apt
  params:
    name: nginx
    state: present

- module: service
  params:
    name: nginx
    state: started

- module: command
  params:
    command: echo "Hello World" > /tmp/hello.txt

- module: copy
  params:
    src: app/config.txt
    dest: /etc/myapp/config.txt
    backup: true

- module: sysctl
  params:
    attribute: net.core.somaxconn
    value: 8192
    permanent: true
```

### Exécution

```bash
python execute_tasks.py -f todos.yml -i inventory.yml
```

### Options en ligne de commande

```bash
python execute_tasks.py --help

Options:
  -f, --file TEXT       Chemin vers le fichier YAML des tâches [required]
  -i, --inventory TEXT  Chemin vers le fichier YAML de l'inventaire [required]
  --help                Afficher ce message d'aide
```

## 📚 Documentation des modules

### Module `command`

Exécute une commande shell sur le serveur distant.

```yaml
- module: command
  params:
    command: |
      echo "Multi-line"
      echo "commands"
```

### Module `apt`

Gère les paquets Debian/Ubuntu.

```yaml
- module: apt
  params:
    name: nginx # Nom du paquet
    state: present # present ou absent
```

### Module `sysctl`

Configure les paramètres du noyau Linux.

```yaml
- module: sysctl
  params:
    attribute: net.core.somaxconn
    value: 8192
    permanent: false # true pour rendre permanent (/etc/sysctl.conf)
```

### Module `service`

Gère les services systemd.

```yaml
- module: service
  params:
    name: nginx
    state: started # started, stopped, ou restarted
```

### Module `copy`

Copie des fichiers locaux vers le serveur distant.

```yaml
- module: copy
  params:
    src: local/file.txt
    dest: /remote/path/file.txt
    backup: true # Créer une sauvegarde si le fichier existe
```

## 🗂️ Structure du projet

```
homemade-ansible/
├── execute_tasks.py      # Script principal
├── connection.py         # Gestion des connexions SSH
├── inventory.yml         # Configuration des hôtes (à ne pas committer)
├── inventory.yml.example # Template d'inventaire
├── todos.yml             # Définition des tâches
├── requirements.txt      # Dépendances Python
├── README.md            # Documentation
├── homeAnsible/         # Environnement virtuel
└── app/                 # Fichiers d'application
```

## 🔒 Sécurité

⚠️ **Bonnes pratiques de sécurité** :

1. **Ne jamais committer** `inventory.yml` avec des mots de passe
2. Utilisez des **clés SSH** plutôt que des mots de passe quand c'est possible
3. Ajoutez `inventory.yml` à votre `.gitignore`
4. Restreignez les permissions des fichiers sensibles : `chmod 600 inventory.yml`
5. Utilisez des **variables d'environnement** pour les secrets

### Utilisation de clés SSH (recommandé)

```yaml
hosts:
  server:
    ssh_address: 192.168.1.100
    ssh_port: 22
    identifier:
      ssh_user: admin
      ssh_key_file: ~/.ssh/id_rsa # Utiliser une clé SSH
      sudo_password: ${SUDO_PASSWORD} # Variable d'environnement
```

## 🛠️ Développement

### Dépendances principales

- **paramiko** : Client SSH pour Python
- **pyyaml** : Parser YAML
- **click** : Interface en ligne de commande
- **black** : Formatage du code

### Formatage du code

```bash
black .
```

## 📝 Exemples d'utilisation

### Exemple 1 : Déploiement d'un serveur web

```yaml
- module: apt
  params:
    name: nginx
    state: present

- module: copy
  params:
    src: app/index.html
    dest: /var/www/html/index.html

- module: service
  params:
    name: nginx
    state: restarted
```

### Exemple 2 : Configuration système

```yaml
- module: sysctl
  params:
    attribute: vm.swappiness
    value: 10
    permanent: true

- module: sysctl
  params:
    attribute: net.ipv4.tcp_tw_reuse
    value: 1
    permanent: true
```

### Exemple 3 : Gestion de services Docker

```yaml
- module: apt
  params:
    name: docker.io
    state: present

- module: service
  params:
    name: docker
    state: started

- module: command
  params:
    command: docker ps -a
```

## 🐛 Dépannage

### Erreur de connexion SSH

```
Connection timeout when connecting to server
```

**Solutions** :

- Vérifiez que le serveur est accessible : `ping <server_ip>`
- Vérifiez le port SSH : `telnet <server_ip> <port>`
- Vérifiez les règles de pare-feu

### Erreur d'authentification

```
SSH connection failed: Authentication failed
```

**Solutions** :

- Vérifiez les identifiants (user/password)
- Vérifiez les permissions de la clé SSH : `chmod 600 ~/.ssh/id_rsa`
- Testez la connexion manuellement : `ssh user@server`

### Erreur de permissions sudo

```
[sudo] password for user:
```

**Solutions** :

- Ajoutez `sudo_password` dans votre inventaire
- Configurez sudo sans mot de passe (NOPASSWD) pour l'utilisateur

## 🔮 Améliorations futures

- [ ] Module `template` avec support Jinja2
- [ ] Exécution parallèle sur plusieurs hôtes
- [ ] Mode dry-run (simulation)
- [ ] Chiffrement des mots de passe (vault)
- [ ] Support de tags pour filtrer les tâches
- [ ] Idempotence améliorée
- [ ] Gestion des rôles
- [ ] Module `git` pour cloner des dépôts
- [ ] Module `user` pour gérer les utilisateurs
- [ ] Support des handlers (notifications)

## 📄 Licence

Ce projet est un outil éducatif et open-source. Utilisez-le librement !

## 👨‍💻 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :

- Signaler des bugs
- Proposer de nouvelles fonctionnalités
- Améliorer la documentation
- Ajouter de nouveaux modules

## 🙏 Remerciements

Projet inspiré par [Ansible](https://www.ansible.com/), l'outil d'automatisation IT leader du marché.

---

**Note** : Ceci est une version simplifiée d'Ansible à des fins éducatives. Pour une utilisation en production, utilisez l'outil officiel Ansible.
