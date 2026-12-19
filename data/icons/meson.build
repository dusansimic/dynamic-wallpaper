scalable_dir = 'hicolor' / 'scalable' / 'apps'
if profile == 'development'
  icon_src = scalable_dir / '@0@.Devel.svg'.format(base_id)
else
  icon_src = scalable_dir / '@0@.svg'.format(base_id)
endif
install_data(
  icon_src,
  install_dir: get_option('datadir') / 'icons' / scalable_dir,
  rename: '@0@.svg'.format(app_id),
)

symbolic_dir = 'hicolor' / 'symbolic' / 'apps'
install_data(
  symbolic_dir / '@0@-symbolic.svg'.format(base_id),
  install_dir: get_option('datadir') / 'icons' / symbolic_dir,
  rename: '@0@-symbolic.svg'.format(app_id),
)
