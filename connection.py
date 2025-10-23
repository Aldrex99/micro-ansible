from paramiko import SSHClient, AutoAddPolicy
import socket
import sys
import os


def create_ssh_client(
    server_ip, server_port, username, password=None, key_filename=None
):
    print("Creating SSH client...")
    print(f"Server IP: {server_ip}, Port: {server_port}, Username: {username}")

    client = SSHClient()

    # Load system host keys and set policy to auto-add unknown hosts
    client.load_system_host_keys()
    client.set_missing_host_key_policy(AutoAddPolicy())

    try:
        # Try to connect with different authentication methods
        if key_filename and os.path.exists(key_filename):
            print(f"Using SSH key: {key_filename}")
            client.connect(
                hostname=server_ip,
                port=server_port,
                username=username,
                key_filename=key_filename,
                timeout=30,
                banner_timeout=30,
                auth_timeout=30,
            )
        elif password:
            print("Using password authentication")
            client.connect(
                hostname=server_ip,
                port=server_port,
                username=username,
                password=password,
                timeout=30,
                banner_timeout=30,
                auth_timeout=30,
            )

        print("SSH connection established successfully!")
        return client

    except socket.timeout:
        print(f"Connection timeout when connecting to {server_ip}:{server_port}")
        raise
    except socket.gaierror as e:
        print(f"DNS resolution error for {server_ip}: {e}")
        raise
    except Exception as e:
        print(f"SSH connection failed: {e}")
        raise
