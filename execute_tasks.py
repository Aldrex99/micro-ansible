import os
import logging
from datetime import datetime
from typing import Dict, List, Any
import yaml
import click
from connection import create_ssh_client


# Config logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


class TaskExecutor:
    """Classe pour gérer l'exécution de tâches sur des serveurs distants"""

    def __init__(self, client, sudo_password=None):
        """Initialise l'exécuteur de tâches avec un client SSH"""
        self.client = client
        self.sudo_password = sudo_password

    def execute_command(self, command: str, use_sudo=False) -> Dict[str, Any]:
        """Exécute une commande shell sur le serveur distant"""
        try:
            command = f"sudo -S {command}"
            stdin, stdout, stderr = self.client.exec_command(command)
            
            if use_sudo and self.sudo_password:
                stdin.write(f"{self.sudo_password}\n")
                stdin.flush()
            
            exit_code = stdout.channel.recv_exit_status()
            output = stdout.read().decode().strip()
            errors = stderr.read().decode().strip()
            
            if "[sudo] password for" in errors:
                lines = errors.split("\n")
                errors = "\n".join([line for line in lines if "[sudo] password for" not in line]).strip()

            return {
                "success": exit_code == 0,
                "stdout": output,
                "stderr": errors,
                "exit_code": exit_code,
            }
        except Exception as e:
            return {"success": False, "stdout": "", "stderr": str(e), "exit_code": -1}

    def module_command(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Module command : exécution de commandes shell"""
        if params is None:
            return {"success": False, "message": "Paramètres manquants"}

        command = params.get("command", "")
        if not command:
            return {"success": False, "message": "Aucune commande spécifiée"}

        result = self.execute_command(command)
        if result["success"]:
            return {
                "success": True,
                "message": f"Commande personnalisée exécutée : {command}",
            }
        else:
            return {
                "success": False,
                "message": f"Échec de la commande : {result['stderr']}",
            }

    def module_apt(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Module apt : installation ou suppression de paquets Debian"""
        if params is None:
            return {"success": False, "message": "Paramètres manquants"}

        package_name = params.get("name", "")
        state = params.get("state", "present")

        if not package_name:
            return {"success": False, "message": "Nom de paquet non spécifié"}

        if state == "present":
            # Verify if the package is already installed
            check_cmd = f"dpkg -l | grep -q '^ii.*{package_name}'"
            check_result = self.execute_command(check_cmd)

            if check_result["exit_code"] == 0:
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' déjà installé",
                }

            # Install package
            install_cmd = f"apt-get update && apt-get install -y {package_name}"
            result = self.execute_command(install_cmd, use_sudo=True)

            if result["success"]:
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' installé",
                }
            else:
                return {
                    "success": False,
                    "message": f"Échec de l'installation : {result['stderr']}",
                }

        elif state == "absent":
            remove_cmd = f"apt-get remove -y {package_name}"
            result = self.execute_command(remove_cmd, use_sudo=True)

            if result["success"]:
                return {
                    "success": True,
                    "message": f"Paquet '{package_name}' supprimé",
                }
            else:
                return {
                    "success": False,
                    "message": f"Échec de la suppression : {result['stderr']}",
                }

    def module_sysctl(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Module sysctl : configuration de paramètres noyau"""
        if params is None:
            return {"success": False, "message": "Paramètres manquants"}

        attribute = params.get("attribute", "")
        value = params.get("value", "")
        permanent = params.get("permanent", False)

        if not attribute or value == "":
            return {
                "success": False,
                "message": "Attribut ou valeur non spécifié",
            }

        # Apply the parameter
        sysctl_cmd = f"sysctl -w {attribute}={value}"
        result = self.execute_command(sysctl_cmd, use_sudo=True)

        if not result["success"]:
            return {
                "success": False,
                "message": f"Échec de configuration sysctl : {result['stderr']}",
            }

        # If permanent, append to /etc/sysctl.conf
        if permanent:
            persist_cmd = f"echo '{attribute}={value}' | tee -a /etc/sysctl.conf"
            self.execute_command(persist_cmd, use_sudo=True)
            return {
                "success": True,
                "message": f"Paramètre système '{attribute}' = {value} (permanent)",
            }
        else:
            return {
                "success": True,
                "message": f"Paramètre système '{attribute}' = {value} (non permanent)",
            }

    def module_service(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Module service : démarrage ou arrêt de services"""
        if params is None:
            return {"success": False, "message": "Paramètres manquants"}

        service_name = params.get("name", "")
        state = params.get("state", "started")

        if not service_name:
            return {"success": False, "message": "Nom de service non spécifié"}

        action_map = {
            "started": "start",
            "stopped": "stop",
            "restarted": "restart",
        }

        action = action_map.get(state, "start")
        service_cmd = f"systemctl {action} {service_name}"
        result = self.execute_command(service_cmd, use_sudo=True)

        if result["success"]:
            return {
                "success": True,
                "message": f"Service '{service_name}' {state.replace('ed', 'é')}",
            }
        else:
            return {
                "success": False,
                "message": f"Échec du service : {result['stderr']}",
            }

    def module_copy(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Module copy : copie de fichier local vers serveur distant"""
        if params is None:
            return {"success": False, "message": "Paramètres manquants"}

        src = params.get("src", "")
        dest = params.get("dest", "")
        backup = params.get("backup", False)

        if not src or not dest:
            return {
                "success": False,
                "message": "Source ou destination non spécifiée",
            }

        # Verify if the source file exists locally
        if not os.path.exists(src):
            return {
                "success": False,
                "message": f"Fichier source '{src}' introuvable localement",
            }

        # Backup if requested
        if backup:
            backup_cmd = f"[ -f {dest} ] && cp {dest} {dest}.backup || true"
            self.execute_command(backup_cmd, use_sudo=True)

        # Upload the file
        try:
            sftp = self.client.open_sftp()
            # Upload to /tmp then move with sudo if needed
            temp_dest = f"/tmp/{os.path.basename(src)}"
            sftp.put(src, temp_dest)
            sftp.close()

            # If the destination is not /tmp, move with sudo
            if dest != temp_dest:
                move_cmd = f"mv {temp_dest} {dest}"
                result = self.execute_command(move_cmd, use_sudo=True)
                if not result["success"]:
                    return {
                        "success": False,
                        "message": f"Échec du déplacement : {result['stderr']}",
                    }

            return {
                "success": True,
                "message": f"Fichier {src} uploadé vers {dest}",
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Échec de l'upload : {str(e)}",
            }

    def execute_task(self, task: Dict[str, Any], host_name: str, results: Dict[str, Any]) -> None:
        """Exécute une tâche individuelle"""
        module = task.get("module", "")
        params = task.get("params", {})

        module_handlers = {
            "command": self.module_command,
            "apt": self.module_apt,
            "sysctl": self.module_sysctl,
            "service": self.module_service,
            "copy": self.module_copy,
        }

        handler = module_handlers.get(module)
        if not handler:
            result = {"success": False, "message": f"Module '{module}' non supporté"}
        else:
            result = handler(params)

        # Save the result
        if result["success"]:
            print(f"[{host_name}] ✅ {result['message']}")
            results["success"] += 1
        else:
            print(f"[{host_name}] ❌ {result['message']}")
            results["failed"] += 1

        results["tasks"].append(result)

    @staticmethod
    def load_yaml_file(file_path: str) -> Any:
        """Charge un fichier YAML"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.error(f"Fichier '{file_path}' introuvable")
            return None
        except yaml.YAMLError as e:
            logger.error(f"Erreur de parsing YAML : {e}")
            return None


@click.command()
@click.option(
    "-f",
    "--file",
    "tasks_file",
    required=True,
    type=click.Path(exists=True),
    help="Chemin vers le fichier YAML des tâches",
)
@click.option(
    "-i",
    "--inventory",
    "inventory_file",
    required=True,
    type=click.Path(exists=True),
    help="Chemin vers le fichier YAML de l'inventaire",
)
def main(tasks_file: str, inventory_file: str):
    """
    Exécute des tâches sur des serveurs distants via SSH.

    Exemple d'utilisation :
        python execute_tasks.py -f todos.yaml -i inventory.yaml
    """
    # Load inventory
    inventory = TaskExecutor.load_yaml_file(inventory_file)
    if not inventory or "hosts" not in inventory:
        logger.error("Inventaire invalide")
        return

    # Load tasks
    tasks = TaskExecutor.load_yaml_file(tasks_file)
    if not tasks:
        logger.error("Fichier de tâches invalide")
        return

    # Execute tasks for each host
    for host_name, host_config in inventory["hosts"].items():
        # Extract connection parameters
        server_ip = host_config.get("ssh_address")
        server_port = host_config.get("ssh_port", 22)

        identifier = host_config.get("identifier", {})
        username = identifier.get("ssh_user")
        password = identifier.get("ssh_password")
        key_filename = identifier.get("ssh_key_file")
        sudo_password = identifier.get("sudo_password") or password

        if not server_ip or not username:
            logger.error(f"Paramètres de connexion manquants pour {host_name}")
            continue

        # Expand the SSH key path
        if key_filename:
            key_filename = os.path.expanduser(key_filename)

        # SSH connection
        logger.info(f"Connecting to {host_name} ({server_ip}:{server_port})")

        try:
            client = create_ssh_client(
                server_ip=server_ip,
                server_port=server_port,
                username=username,
                password=password,
                key_filename=key_filename,
            )

            # Create task executor
            executor = TaskExecutor(client, sudo_password=sudo_password)

            # Execute tasks
            results = {"success": 0, "failed": 0, "tasks": []}
            for task in tasks:
                executor.execute_task(task, host_name, results)

            # Show summary
            logger.info(f"Fin de traitement pour {host_name}")
            total_tasks = results["success"] + results["failed"]
            if results["failed"] == 0:
                print(
                    f"\nRésumé : ✔️\n{host_name} : {results['success']} "
                    f"tâches réussies / {total_tasks}"
                )
            else:
                print(
                    f"\nRésumé : ⚠️\n{host_name} : {results['success']} "
                    f"tâches réussies / {total_tasks}, "
                    f"{results['failed']} échec(s)"
                )

            # Close connection
            client.close()

        except Exception as e:
            logger.error(f"Erreur lors du traitement de {host_name} : {e}")


if __name__ == "__main__":
    main()
