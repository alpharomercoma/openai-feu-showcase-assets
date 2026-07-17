from cpe_intruder_common import gen_dxf as _gen_dxf
from cpe_intruder_common import placed_module_assembly, write_interface, write_zone_map


def gen_step():
    return placed_module_assembly()


def gen_dxf():
    return _gen_dxf()


if __name__ == "__main__":
    write_zone_map()
    write_interface()
