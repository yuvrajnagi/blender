# SPDX-License-Identifier: GPL-2.0-or-later
"""Blender's Moldova startup template."""
from pathlib import Path
from time import monotonic

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

DIRECTORY = Path(__file__).resolve().parent
THEME = DIRECTORY.parents[2] / "presets" / "interface_theme" / "Moldova.xml"
PALETTE = (("Flag blue", "0046AE"), ("Flag yellow", "FFD200"), ("Flag red", "CC092F"))
CAMERA_PREFIX = "View · "
VIEWS = (
    ("All Moldova", 1, 'WORLD'),
    ("Orheiul Vechi", 49, 'MESH_CONE'),
    ("Sunflower fields", 97, 'LIGHT_SUN'),
    ("Cricova vineyard", 145, 'CURVE_DATA'),
    ("Chișinău Triumphal Arch", 193, 'HOME'),
)
_draw_handle = None
_shader = None
_batch = None
_texture = None
_epoch = 0


def _make_flag_renderer():
    global _shader, _batch, _texture
    surface = gpu.types.GPUStageInterfaceInfo("moldova_flag_surface")
    surface.smooth('VEC2', "uv")
    info = gpu.types.GPUShaderCreateInfo()
    info.push_constant('VEC2', "tile")
    info.push_constant('FLOAT', "vertical_scale")
    info.push_constant('FLOAT', "center_height")
    info.sampler(0, 'FLOAT_2D', "atlas")
    info.vertex_in(0, 'VEC2', "position")
    info.vertex_out(surface)
    info.fragment_out(0, 'VEC4', "frag_color")
    info.vertex_source("""
        void main() {
            uv = position * 0.5 + 0.5;
            gl_Position = vec4(position, 0.9999999, 1.0);
        }
    """)
    info.fragment_source("""
        void main() {
            vec2 flag_uv = vec2(uv.x, clamp((uv.y - center_height) * vertical_scale + 0.5, 0.0, 1.0));
            vec2 padded_uv = mix(vec2(0.001, 0.002), vec2(0.999, 0.998), flag_uv);
            vec3 flag = texture(atlas, (tile + padded_uv) / vec2(4.0, 8.0)).rgb;
            frag_color = vec4(flag, 1.0);
        }
    """)
    _shader = gpu.shader.create_from_info(info)
    _batch = batch_for_shader(_shader, 'TRI_FAN', {
        "position": ((-1, -1), (1, -1), (1, 1), (-1, 1)),
    })
    image = bpy.data.images.load(str(DIRECTORY / "flag_frames.png"), check_existing=True)
    _texture = gpu.texture.from_image(image)


def _draw_flag():
    global _texture
    wm = bpy.context.window_manager
    mode = wm.moldova_flag
    if mode == 'OFF':
        return
    if _texture is None:
        _make_flag_renderer()
    frame = int((monotonic() - _epoch) / .08) % 32 if mode == 'ANIMATED' else 0
    old_test = gpu.state.depth_test_get()
    old_mask = gpu.state.depth_mask_get()
    try:
        # The quad is behind the models, so only empty pixels show the flag.
        gpu.state.depth_test_set('LESS_EQUAL')
        gpu.state.depth_mask_set(False)
        _shader.bind()
        _shader.uniform_sampler("atlas", _texture)
        _shader.uniform_float("tile", (frame % 4, 7 - frame // 4))
        region = bpy.context.region
        space = bpy.context.space_data
        camera = bpy.context.scene.camera
        showcase = (space.region_3d.view_perspective == 'CAMERA' and
                    camera is not None and camera.name == CAMERA_PREFIX + "All Moldova")
        scale = 2 * region.height / max(region.width, 1)
        _shader.uniform_float("vertical_scale", max(2.35 if showcase else 1.0, scale))
        _shader.uniform_float("center_height", .115 if showcase else .5)
        _batch.draw(_shader)
    finally:
        gpu.state.depth_mask_set(old_mask)
        gpu.state.depth_test_set(old_test)


def _redraw(context):
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                for region in area.regions:
                    if region.type == 'WINDOW':
                        region.tag_redraw()


def _animate():
    if bpy.context.window_manager.moldova_flag == 'ANIMATED':
        _redraw(bpy.context)
    return .08


def _apply_theme():
    if THEME.is_file():
        bpy.ops.script.execute_preset(
            filepath=str(THEME), menu_idname="USERPREF_MT_interface_theme_presets",
        )
def _show_panel():
    for window in bpy.context.window_manager.windows:
        if window.workspace.name != "Moldova":
            continue
        for area in window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            for region in area.regions:
                if region.type == 'UI':
                    try:
                        region.active_panel_category = "Moldova"
                    except (AttributeError, RuntimeError, TypeError):
                        if monotonic() - _epoch < 10:
                            return .5



class MOLDOVA_OT_view(bpy.types.Operator):
    """Look at a part of the Moldova diorama"""
    bl_idname = "moldova.view"
    bl_label = "Visit Moldova"

    view: bpy.props.IntProperty()

    def execute(self, context):
        name, frame, _icon = VIEWS[self.view]
        camera = context.scene.objects.get(CAMERA_PREFIX + name)
        if camera is None or camera.type != 'CAMERA':
            self.report({'WARNING'}, "Open the Moldova starter scene to visit this location")
            return {'CANCELLED'}
        context.scene.frame_set(frame)
        context.scene.camera = camera
        context.space_data.camera = camera
        context.space_data.region_3d.view_perspective = 'CAMERA'
        context.space_data.region_3d.view_camera_offset = (.055, 0)
        context.space_data.region_3d.view_camera_zoom = 22 if frame == 1 else 14
        return {'FINISHED'}


class MOLDOVA_OT_flag_color(bpy.types.Operator):
    """Apply a color from Moldova's flag to the active object"""
    bl_idname = "moldova.flag_color"
    bl_label = "Apply flag color"
    bl_options = {'REGISTER', 'UNDO'}

    color: bpy.props.IntProperty(min=0, max=2)

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return (obj is not None and obj.is_editable and obj.mode == 'OBJECT' and
                obj.type in {'MESH', 'CURVE', 'SURFACE', 'FONT'} and
                (len(obj.material_slots) > 0 or obj.data.is_editable))

    def execute(self, context):
        obj = context.active_object
        name, hex_value = PALETTE[self.color]
        mat = bpy.data.materials.get(name)
        if mat is None:
            def linear(component):
                value = int(component, 16) / 255
                return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4

            rgba = tuple(linear(hex_value[i:i + 2]) for i in (0, 2, 4)) + (1,)
            mat = bpy.data.materials.new(name)
            mat.diffuse_color = rgba
            mat.use_nodes = True
            mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = rgba
        if not obj.material_slots:
            if obj.data.users > 1:
                obj.data = obj.data.copy()
            obj.data.materials.append(mat)
        slot = obj.material_slots[obj.active_material_index]
        slot.link = 'OBJECT'
        slot.material = mat
        return {'FINISHED'}


class MOLDOVA_PT_journey(bpy.types.Panel):
    bl_label = "Explore Moldova"
    bl_idname = "MOLDOVA_PT_journey"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Moldova"

    def draw(self, context):
        layout = self.layout
        layout.label(text="A country in bloom")
        if context.scene.objects.get(CAMERA_PREFIX + "All Moldova"):
            tour = layout.column(align=True)
            for index, (name, _frame, icon) in enumerate(VIEWS):
                button = tour.operator("moldova.view", text=name, icon=icon,
                                       depress=context.scene.camera is context.scene.objects.get(CAMERA_PREFIX + name))
                button.view = index
        layout.separator()
        layout.label(text="Viewport flag")
        layout.prop(context.window_manager, "moldova_flag", expand=True)
        layout.prop(context.space_data.overlay, "show_overlays", text="Editing overlays")
        layout.separator()
        layout.label(text="Flag colors for your model")
        palette = layout.row(align=True)
        for index, (name, _hex_value) in enumerate(PALETTE):
            palette.operator("moldova.flag_color", text=name.removeprefix("Flag ").title()).color = index


classes = (MOLDOVA_OT_view, MOLDOVA_OT_flag_color, MOLDOVA_PT_journey)


@bpy.app.handlers.persistent
def _reset_flag(_):
    global _texture
    _texture = None


def register():
    global _epoch, _draw_handle
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.moldova_flag = bpy.props.EnumProperty(
        name="Viewport flag",
        items=(
            ('ANIMATED', "Animated", "Play the waving Moldovan flag"),
            ('STILL', "Still", "Pause the flag on its first frame"),
            ('OFF', "Off", "Use Blender’s regular viewport background"),
        ),
        default='ANIMATED',
        update=lambda self, context: _redraw(context),
    )
    bpy.app.handlers.load_post.append(_reset_flag)
    if not bpy.app.background:
        _epoch = monotonic()
        _draw_handle = bpy.types.SpaceView3D.draw_handler_add(
            _draw_flag, (), 'WINDOW', 'POST_VIEW',
        )
        bpy.app.timers.register(_animate, persistent=True)
        bpy.app.timers.register(_apply_theme, first_interval=.25)
        bpy.app.timers.register(_show_panel, first_interval=1.25)


def unregister():
    global _draw_handle, _shader, _batch, _texture
    if _draw_handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handle, 'WINDOW')
        _draw_handle = None
    for callback in (_animate, _apply_theme, _show_panel):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    bpy.app.handlers.load_post.remove(_reset_flag)
    _shader = _batch = _texture = None
    del bpy.types.WindowManager.moldova_flag
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
