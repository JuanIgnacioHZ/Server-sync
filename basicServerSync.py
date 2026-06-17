#!/usr/bin/python3
'''
    Script que se encarga de la sincronización de carpeta de interés con el
sevidor samba a través de rsync
'''

import pdb          # Use: set_trce
import os           # Use: system, chdir, getcwd
import socket       # Use: gethostname
import json         # Use: configuration handling
import argparse     # Use: get arguments from terminal
import subprocess   # Use: popen, PIPE

# Declaración de funciones
def obtener_hostname():
    '''Obtiene el hostname de la computadora actual.

    Parameters
    ----------
    None

    Returns
    -------
    hostname : str
        Hostname de la computadora
    '''
    # Comando para obtener hostname
    proceso_hostname = subprocess.Popen("hostname",
                                        stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE)
    hostname = str(proceso_hostname.communicate()[0])   # Obtiene el hostname
    hostname = hostname.replace("b'", '')
    hostname = hostname.replace("\\n'", '')
    return hostname


def obtener_usuario():
    '''Obtiene el usuario actual.

    Parameters
    ----------
    None

    Returns
    -------
    usuario : str
        Nombre del usuario que corre el programa.
    '''
    # Comando para obtener usuario
    proceso_usuario = subprocess.Popen("whoami",
                               stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    usuario = str(proceso_usuario.communicate()[0])    # Obtiene el hostname
    usuario = usuario.replace("b'", '')
    usuario = usuario.replace("\\n'", '')
    return usuario


def leer_config(hostname, usuario_actual):
    '''Lee el archivo de configuración de ~/.config/basicServerSync/config.json.

        La configuración es sólo lectura, hay que hacer las funciones que
    escriban la configuración. La codificación se realiza medainte json.

    Parameters
    ----------
    hostname : str
        Nombre de la computadora en que se ejecuta el script
    usuario_actual : 
        Nombre de usuario que ejecuta el script

    Returns
    -------
    config : dict
        Diccionarios con el listado de directorios y la ubicación de ellos
    dentro de la computadora indicada en hostname.
    '''
    # Antes que nada, se obtien el directorio de configuración para el usuario
    # actual
    ruta_config = ("/home/" +
                   usuario_actual +
                   "/.config/basicServerSync/config.json")
    # Empieza por obtener los datos
    archivo_configuracion = open(ruta_config, 'r')
    configuracion = archivo_configuracion.read()    # Se lee la configuración
                                                    # como str.
    archivo_configuracion.close()
    configuracion = json.loads(configuracion)       # Parser de json a dict
    # Se separa el listado de directorios de la configuración de la computadora
    # actual
    listado_directorios = configuracion['Directorios']
    rutas_locales = configuracion[hostname]
    server = configuracion["Server"]

    # Se validan los datos obtenidos
    if not(len(listado_directorios) + 1 == len(rutas_locales)):
        print("Error: La cantidad de directorios a sincronizar difiere de ",
              "la cantidad descrita para la computadora ", hostname)
        raise ValueError
        return None
    # Si se llega aquí, todo está en orden en la configuración
    config = {"directorios": listado_directorios,
              "rutas": rutas_locales,
              "server": server}

    return config


def sincronizar_directorios(args, config):
    '''Carga o descarga archivos del servidor mediante rsync.

    Parameters
    ----------
    args : Namespace
        Argumentos de CLI según se requiera.
    config : dict
        Configuración actual del sistema: servidor, directorios y rutas

    Returns
    -------
    None
    '''
    # Se recupera el contexto de la configuración
    server = config["server"]
    directorios = config["directorios"]
    rutas = config["rutas"]

    # Dirección del servidor
    dir_serv = server["remote_usr"] + "@" + server["ip"] + ":" + server["remote_dir"]
    # Se crea la lista de rutas a sincronizar. Si se indican
    # dentro de los argumentos y son válidos, se toman esos en cuenta, si
    # son inválidos, se salta error. Mientras que si -d es None,
    # se sincronizan todos.
    a_sync = []
    total_rutas = [i[1] for i in directorios.items()]
    if (args.directorios is None):
        print("\tNo se indicaron rutas particulares, de modo que se",
              "sincronizan todas.")
        a_sync = [i for i in directorios.keys()]  # Se toman todos los id's
    else:   # El caso intersante: se indican unos cuantos
        a_sync = args.directorios   # Aquí había un bug, tiene que igualarse
                                    # la lista, no sólo el primer elemento

        # Con la lista de rutas ingresados, se valida si los rutas
        # solicitados existen entre los que se toman en cuenta. Si no se
        # cumple, falla. Y si es válido, reemplaza el nombre por el id
        for i in range(len(a_sync)):
            # pdb.set_trace()
            if not(a_sync[i] in total_rutas): # Detecta entradas inválidas
                print("\tError: se intentó sincronizar un directorio que no ",
                      "está ingresado en el sistema, revisar entrada o ",
                      "agregarlo desde el servidor.")
                print('\ta_sync: ', a_sync,
                      ' total_rutas:', total_rutas)
                raise ValueError
            else:   # Agrega las entradas válidas
                # Si todo está correcto, se asignan los id's a sincronizar
                a_sync[i] = (total_rutas.index(a_sync[i]))
    # Llegado este punto, se tiene un vector a_sync con los id's de los
    # rutas a sincronizar y se procede a cargar o descargar del servidor
    for i in a_sync:
        # Se asignan las carpetas de destino y de fuente según se solicitó
        print(directorios[str(i)], ':')
        src = ''
        dst = ''
        if args.subir:
            print("\tCargando directorio", directorios[str(i)], "al servidor.")
            if (rutas[str(i)] == 'None'): # Excepción para saltar
                src = None                      # rutas desde cfg
            else:
                src = rutas[str(i)]       # Fuente: disp. actual
            dst = dir_serv + str(i) + "/"       # Destino: servidor
        elif args.bajar:
            print("\tDescargando directorio", directorios[str(i)], "del servidor.")
            src = dir_serv + str(i) + "/*"      # Fuente: servidor
            if (rutas[str(i)] == 'None'): # Excepción para saltar
                dst = None                      # rutas desde cfg
            else:
                dst = rutas[str(i)] + "/../"  # Destino: disp. actual
        # Se empieza por armar el comando de rsync
        
        # Código de os.system:
        if ((src is None) or (dst is None)):    # Excepción para saltar
                                                # directorio desde cfg
            # pdb.set_trace()
            print("\tSe indicó que el directorio ",
                  total_rutas[int(i)], " ", 
                  "está asociado a las direcciones: \n",
                  "\t src: ", src, " \n",
                  "\t dst: ", dst, " \n",
                  "\ty dado que se incluye 'None', se salta el directorio.",
                  "\n\n")
            continue

        # Se genera la lista de archivos a excluir
        patrones_a_excluir = ""
        for i in server["rsync_exclude"]:
            patrones_a_excluir += f"--exclude='{server["rsync_exclude"][i]}' "

        # Se forma el comando de sincronización
        comando_rsync =  ('rsync' + ' ' +
                          '--update' + ' ' +
                          f'--chown={server["remote_usr"]}:{server["remote_grp"]}' + ' ' +
                          '-av' + ' ' +
                          '-e' + ' ' +
                          ('"ssh -i ' + rutas['ssh_key']) + '" ' +
                          patrones_a_excluir + 
                          "'" + src + "' " +
                          "'" + dst + "'")
        print("\tComando a ejecutar: \n\t", comando_rsync)
        print("\tResultado de la ejecución del comando: \n")
        resultado = os.system(comando_rsync)
        print('\n')
        if (resultado == 0):
            print("\tDirectorio ",
                  directorios[str(i)],
                  " sincronizado exitosamente.")
            print("\tCódigo de error: ", resultado)
        else:
            print("\tHubo un error en la transferencia.")
            print("\tCódigo de error: ", resultado)
        print('\n')
    return None 


def listado(hostname, usuario_actual, config):
    '''Lista los directorios disponibles para sincronizar.

    Parameters
    ----------
    hostname : str
        Nombre de la computadora en que se ejecuta el script
    usuario_actual : str
        Nombre de usuario que ejecuta el script
    config : dict
        Configuración actual del sistema: servidor, directorios y rutas

    Returns
    -------
    None
    '''
    # Se obtienen los últimos tiempos de modificación de los directrorios
    # de trabajo
    print('\tDirectorios disponibles para sincronizar:')
    print()
    print(f"\tComputadora:\t{hostname}")
    print(f"\tUsuario:\t{usuario_actual}")
    print()
    print("\tID        Directorio")
    for i in config['directorios']:
        print(f"\t{i}.       {config['directorios'][i]}")


# Inicio del programa
# Declaración de parámetros para CLI
descripcion = ("Sincroniza datos de distintas carpetas desde y hacia el " + 
               "servidor. Se puede configurar para agregar o " +
               "eliminar directorios desde un archivo json.\n" + 
               "Si no se ingresan argumentos, reportará una tabla de los " +
               "últimos accesos a todos los directorios.\n" + 
               "Si se ingresan directorios mediante -d, serán sincronizados" +
               "según las flags -s ó -b, que son excluyentes.")
parser = argparse.ArgumentParser(prog='basicServerSync',
                                 description=descripcion)
parser.add_argument("-s",                   # Cargar archivos al servidor
                    "--subir",
                    help=("Sube archivos al servidor. Si no se especifican " +
                          "directorios (-d) se sincronizan todos."),
                    default=False,
                    action='store_true')
parser.add_argument("-b",                   # Bajar archivos del servidor
                    "--bajar",
                    help=("Baja archivos del servidor. Si no se especifican " +
                          "directorios (-d) se sincronizan todos."),
                    default=False,
                    action='store_true')
parser.add_argument("-l",                   # Lista directorios disponibles
                    "--list",               # para sincronizar
                    help='Lista directorios disponibles para sincronizar.',
                    default=False,
                    action='store_true')
parser.add_argument("-d",                   # Directorios a sincronizar
                    "--directorios",
                    type=str,
                    nargs="+",
                    help='Directorios a sincronizar.'
                    )
parser.add_argument('--version',
                    action='version',
                    version='%(prog)s 0')
args = parser.parse_args()

# En este punto se tienen los argumentos de CLI
hostname = obtener_hostname()
usuario_actual = obtener_usuario()
config = leer_config(hostname, usuario_actual)
# Listado de todos los dirs
directorios = [config['directorios'][i] for i in config['directorios']]
# Aquí se birfurca el programa a dónde se solicite
if ((args.subir or args.bajar) and not(args.bajar == args.subir)):
    sincronizar_directorios(args, config)
elif (args.list):
    listado(hostname, usuario_actual, config)

# Final del programa

