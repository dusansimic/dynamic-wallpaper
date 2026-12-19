project('me.dusansimic.DynamicWallpaper',
          version: '0.2.0',
    meson_version: '>= 1.4.0',
  default_options: [ 'warning_level=2',
                     'werror=false',
                   ],
)

i18n = import('i18n')
gnome = import('gnome')

base_id = 'me.dusansimic.DynamicWallpaper'
if get_option('profile') == 'development'
  app_id = base_id + '.Devel'
  profile = 'development'
else
  app_id = base_id
  profile = 'default'
endif

subdir('data')
subdir('dynamic_wallpaper')
subdir('po')

gnome.post_install(
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)
