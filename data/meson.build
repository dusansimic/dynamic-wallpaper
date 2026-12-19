config = configuration_data()
config.set('app_id', app_id)

subdir('ui')

gnome.compile_resources(base_id,
  '@0@.gresource.xml'.format(base_id),
  gresource_bundle: true,
  install: true,
  install_dir: get_option('datadir') / base_id,
  dependencies: blueprints,
)

desktop_conf = configure_file(
  input: '@0@.desktop.in'.format(base_id),
  output: '@0@.desktop.in'.format(app_id),
  configuration: config,
)

desktop_file = i18n.merge_file(
  input: desktop_conf,
  output: '@0@.desktop'.format(app_id),
  type: 'desktop',
  po_dir: '../po',
  install: true,
  install_dir: get_option('datadir') / 'applications',
)

desktop_utils = find_program('desktop-file-validate', required: false)
if desktop_utils.found()
  test('Validate desktop file', desktop_utils,
    args: [desktop_file],
  )
endif

metainfo_conf = configure_file(
  input: '@0@.metainfo.xml.in'.format(base_id),
  output: '@0@.metainfo.xml.in'.format(app_id),
  configuration: config,
)

metainfo_file = i18n.merge_file(
  input: metainfo_conf,
  output: '@0@.metainfo.xml'.format(app_id),
  po_dir: '../po',
  install: true,
  install_dir: get_option('datadir') / 'metainfo',
)

appstreamcli = find_program('appstreamcli', required: false)
if appstreamcli.found()
  test('Validate metainfo file', appstreamcli,
    args: ['validate', '--no-net', '--explain', metainfo_file],
  )
endif

subdir('icons')
