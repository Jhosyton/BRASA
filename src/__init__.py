def classFactory(iface):
    from .brasa import BRASAPlugin
    return BRASAPlugin(iface)
