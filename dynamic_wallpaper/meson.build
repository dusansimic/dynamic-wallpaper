python = import('python').find_installation('python3')

pkgdatadir = get_option('prefix') / get_option('datadir') / base_id
moduledir = pkgdatadir / 'dynamic_wallpaper'

conf = configuration_data()
conf.set_quoted('APP_ID', app_id)
conf.set_quoted('BASE_ID', base_id)
conf.set_quoted('VERSION', meson.project_version())
conf.set_quoted('PROFILE', profile)
conf.set_quoted('PKGDATADIR', pkgdatadir)
conf.set_quoted('LOCALEDIR', get_option('prefix') / get_option('localedir'))
conf.set_quoted('RESOURCE_PATH', '/me/dusansimic/DynamicWallpaper')

config_py = configure_file(
  input: 'config.py.in',
  output: 'config.py',
  configuration: conf,
)

launcher_conf = configuration_data()
launcher_conf.set('PYTHON', python.full_path())
launcher_conf.set('PKGDATADIR', pkgdatadir)

configure_file(
  input: 'dynamic-wallpaper.in',
  output: app_id,
  configuration: launcher_conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)

install_data(
  '__init__.py',
  'main.py',
  'window.py',
  'file_row.py',
  'wallpaper.py',
  config_py,
  install_dir: moduledir,
)
