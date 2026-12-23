
import adsk.core
import adsk.fusion
import traceback
import math
import os
import json

# ==========================================
# BOREBRIDGE V1.0.2
# Batch supportless counterbore generation
# ==========================================

TOLERANCE = 0.001


def detect_counterbore(face):

    if not adsk.core.Plane.cast(face.geometry):
        raise ValueError('Select a flat counterbore seating face.')

    circular_edges = []

    for edge in face.edges:
        circle = adsk.core.Circle3D.cast(edge.geometry)

        if circle:
            circular_edges.append((edge, circle))

    if len(circular_edges) != 2:
        raise ValueError(
            'Invalid counterbore.\n'
            'Expected two circular edges.'
        )

    circular_edges.sort(key=lambda item: item[1].radius)

    inner_edge, inner_circle = circular_edges[0]
    outer_edge, outer_circle = circular_edges[1]

    center = outer_circle.center

    if inner_circle.center.distanceTo(center) > TOLERANCE:
        raise ValueError('Circular edges are not concentric.')

    r = inner_circle.radius
    R = outer_circle.radius

    bore_wall = None

    for adjacent_face in outer_edge.faces:

        cylinder = adsk.core.Cylinder.cast(
            adjacent_face.geometry
        )

        if cylinder:
            if abs(cylinder.radius - R) < TOLERANCE:
                bore_wall = adjacent_face
                break

    if not bore_wall:
        raise ValueError('Counterbore wall not found.')

    opening_circle = None
    max_distance = 0

    for edge in bore_wall.edges:

        circle = adsk.core.Circle3D.cast(edge.geometry)

        if not circle:
            continue

        if abs(circle.radius - R) > TOLERANCE:
            continue

        distance = center.distanceTo(circle.center)

        if distance > max_distance:
            max_distance = distance
            opening_circle = circle

    if not opening_circle:
        raise ValueError('Counterbore opening not found.')

    axis = opening_circle.center.vectorTo(center)
    axis.normalize()

    return center, r, R, max_distance, axis


def point(x, y):

    return adsk.core.Point3D.create(x, y, 0)


def create_slot_sketch(component, plane, center, r, R, created):

    sketch = component.sketches.add(plane)
    created.append(sketch)
    sketch.name = 'BoreBridge - Rectangular Transition'

    c = sketch.modelToSketchSpace(center)

    cx = c.x
    cy = c.y

    # Intersection of the circular bore
    # with a strip the width of the clearance hole.
    a = math.sqrt(R * R - r * r)

    p1 = point(cx - a, cy - r)
    p2 = point(cx + a, cy - r)
    p3 = point(cx + a, cy + r)
    p4 = point(cx - a, cy + r)

    curves = sketch.sketchCurves
    lines = curves.sketchLines
    arcs = curves.sketchArcs

    # Bottom straight edge
    lines.addByTwoPoints(p1, p2)

    # Right circular end
    arcs.addByThreePoints(
        p2,
        point(cx + R, cy),
        p3
    )

    # Top straight edge
    lines.addByTwoPoints(p3, p4)

    # Left circular end
    arcs.addByThreePoints(
        p4,
        point(cx - R, cy),
        p1
    )

    return sketch


def create_square_sketch(component, plane, center, r, created):

    sketch = component.sketches.add(plane)
    created.append(sketch)
    sketch.name = 'BoreBridge - Square Transition'

    c = sketch.modelToSketchSpace(center)

    sketch.sketchCurves.sketchLines.addTwoPointRectangle(
        point(c.x - r, c.y - r),
        point(c.x + r, c.y + r)
    )

    return sketch


def cut_profile(component, sketch, body, depth, axis, name, created):

    if sketch.profiles.count != 1:
        raise ValueError(
            f'{name}: Expected one closed sketch profile.\n'
            f'Found: {sketch.profiles.count}'
        )

    profile = sketch.profiles.item(0)

    # Determine the sketch's positive normal
    origin = sketch.sketchToModelSpace(
        adsk.core.Point3D.create(0, 0, 0)
    )

    normal_point = sketch.sketchToModelSpace(
        adsk.core.Point3D.create(0, 0, 1)
    )

    normal = origin.vectorTo(normal_point)
    normal.normalize()

    if normal.dotProduct(axis) > 0:
        direction = (
            adsk.fusion.ExtentDirections.PositiveExtentDirection
        )
    else:
        direction = (
            adsk.fusion.ExtentDirections.NegativeExtentDirection
        )

    extrudes = component.features.extrudeFeatures

    ext_input = extrudes.createInput(
        profile,
        adsk.fusion.FeatureOperations.CutFeatureOperation
    )

    extent = adsk.fusion.DistanceExtentDefinition.create(
        adsk.core.ValueInput.createByReal(depth)
    )

    ext_input.setOneSideExtent(extent, direction)

    # Only modify the selected body
    ext_input.participantBodies = [body]

    feature = extrudes.add(ext_input)
    created.append(feature)
    feature.name = name

    sketch.isVisible = False

    return feature


def native_body(body, root):
    """Return editable native body; fail closed for linked or shared instances."""
    if not body or not body.isValid or not body.isSolid:
        raise ValueError('Select a valid solid body.')
    native = body.nativeObject or body
    comp = native.parentComponent
    if comp == root:
        return native
    instances = root.allOccurrencesByComponent(comp)
    if instances.count != 1:
        raise ValueError('Shared or unavailable component; make it independent first.')
    occurrence = instances.item(0)
    while occurrence:
        if occurrence.isReferencedComponent:
            raise ValueError('Externally linked component; edit its source design instead.')
        occurrence = occurrence.assemblyContext
    return native


def measure_face(entity, root, height):
    face = adsk.fusion.BRepFace.cast(entity)
    if not face or not face.isValid:
        raise ValueError('Selection is not a valid face.')
    body = native_body(face.body, root)
    face = face.nativeObject or face
    if face.edges.count != 2:
        raise ValueError('Expected an unmodified annular shoulder with two circular edges.')
    center, r, R, depth, axis = detect_counterbore(face)
    if abs(abs(axis.z)-1) > 0.0001:
        raise ValueError('Only component-local Z-axis counterbores are supported.')
    if R <= math.sqrt(2)*r + TOLERANCE:
        raise ValueError('Counterbore too narrow for bridging.')
    # Both adjacent walls must be internal and the shoulder must face the recess.
    edges = [(e, adsk.core.Circle3D.cast(e.geometry)) for e in face.edges]
    edges.sort(key=lambda pair: pair[1].radius)
    if not _internal_wall(edges[0][0], r, center) or not _internal_wall(edges[1][0], R, center):
        raise ValueError('Not an internal counterbore.')
    ok, normal = face.evaluator.getNormalAtPoint(face.pointOnFace)
    if not ok or normal.dotProduct(axis) > -0.99:
        raise ValueError('Shoulder does not face the larger recess.')
    _validate_shaft_length(face, center, r, axis, height)
    return body, center, r, R, depth, axis


def collect_jobs(entities, root, height):
    jobs, failures = [], []
    for i, entity in enumerate(entities, 1):
        try:
            body, center, r, R, depth, axis = measure_face(entity, root, height)
            if any(j['body'] == body and j['center'].distanceTo(center) < TOLERANCE for j in jobs):
                failures.append(f'Selection {i}: duplicate counterbore.')
                continue
            jobs.append(dict(number=i, body=body, component=body.parentComponent,
                             center=center.copy(), r=r, R=R, axis=axis.copy()))
        except Exception as exc:
            failures.append(f'Selection {i}: {exc}')
    return jobs, failures


def convert_batch(entities, layer_height, preview=False):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise ValueError('Open a Fusion design first.')
    if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
        raise ValueError('A parametric design with design history is required.')
    jobs, failures = collect_jobs(entities, design.rootComponent, layer_height)
    if not jobs:
        if not preview:
            app.userInterface.messageBox('No compatible counterbores.\n\n' +
                                          '\n'.join(failures[:20]), 'BoreBridge')
        return 0
    created = []
    successful = 0
    try:
        for job in jobs:
            body, component = job['body'], job['component']
            center, r, R, axis = job['center'], job['r'], job['R'], job['axis']
            prefix = f'BoreBridge - Hole {job["number"]}'
            if not body.isValid:
                raise ValueError('Target body is no longer valid.')
            planes = component.constructionPlanes
            pi = planes.createInput()
            if not pi.setByOffset(component.xYConstructionPlane,
                                  adsk.core.ValueInput.createByReal(center.z)):
                raise RuntimeError('Could not define shoulder plane.')
            plane = planes.add(pi)
            created.append(plane)
            plane.name = prefix + ' - Shoulder Plane'
            slot = create_slot_sketch(component, plane, center, r, R, created)
            slot.name = prefix + ' - Slot Sketch'
            cut_profile(component, slot, body, layer_height, axis, prefix + ' - Layer 1', created)
            square = create_square_sketch(component, plane, center, r, created)
            square.name = prefix + ' - Square Sketch'
            cut_profile(component, square, body, layer_height*2, axis, prefix + ' - Layer 2', created)
            plane.isLightBulbOn = False
            successful += 1
    except Exception as exc:
        # Best-effort cleanup for preview. Execute additionally aborts its
        # transaction, so an unexpected modeling failure never commits a batch.
        for item in reversed(created):
            try:
                if item and item.isValid:
                    item.deleteMe()
            except Exception:
                pass
        raise RuntimeError(f'{prefix}: {exc}') from exc
    app.activeViewport.refresh()
    if not preview:
        report = (f'Converted: {successful}\nSkipped: {len(failures)}\n'
                  f'Layer height: {layer_height*10:.2f} mm\n'
                  f'Transition thickness: {layer_height*20:.2f} mm')
        if failures:
            report += '\n\nSkipped selections (first 20):\n' + '\n'.join(failures[:20])
        app.userInterface.messageBox(report, 'BoreBridge V1.0.2')
    return successful


# Native Fusion command lifecycle.
CMD_ID = 'MM_BoreBridge_Convert'
PANEL_ID = 'SolidScriptsAddinsPanel'
_handlers = []
_command_handlers = []


def _ui():
    return adsk.core.Application.get().userInterface


def _panel(ui):
    workspace = ui.workspaces.itemById('FusionSolidEnvironment')
    return workspace.toolbarPanels.itemById(PANEL_ID) if workspace else None


def _internal_wall(edge, radius, center):
    for f in edge.faces:
        cyl = adsk.core.Cylinder.cast(f.geometry)
        if not cyl or abs(cyl.radius - radius) > TOLERANCE:
            continue
        p = f.pointOnFace
        axis = cyl.axis.copy()
        axis.normalize()
        radial = center.vectorTo(p)
        axial = axis.copy()
        axial.scaleBy(radial.dotProduct(axis))
        radial.subtract(axial)
        if not radial.normalize():
            continue
        ok, normal = f.evaluator.getNormalAtPoint(p)
        if ok and normal.dotProduct(radial) < -0.99:
            return f
    return None


def _validate_shaft_length(face, center, r, axis, height):
    for edge in face.edges:
        circle = adsk.core.Circle3D.cast(edge.geometry)
        if not circle or abs(circle.radius-r) > TOLERANCE:
            continue
        wall = _internal_wall(edge, r, center)
        if not wall:
            continue
        for e in wall.edges:
            c = adsk.core.Circle3D.cast(e.geometry)
            if c and abs(c.radius-r) < TOLERANCE:
                if center.vectorTo(c.center).dotProduct(axis) > 2*height + TOLERANCE:
                    return
    raise ValueError('Clearance cylinder is too short for the chosen layer height.')


def scan_bodies(bodies, root, height):
    found, seen = [], []
    rejected = unsupported = 0
    for body in bodies:
        try:
            native = native_body(body, root)
        except Exception:
            unsupported += 1
            continue
        if any(native == b for b in seen):
            continue
        seen.append(native)
        # Keep assembly-context faces for selection/highlighting, but measure
        # native faces so all cuts are in the owning component's coordinates.
        for face in body.faces:
            if not adsk.core.Plane.cast(face.geometry) or face.edges.count != 2:
                continue
            if not all(adsk.core.Circle3D.cast(e.geometry) for e in face.edges):
                continue
            try:
                measure_face(face, root, height)
                found.append(face)
            except Exception:
                rejected += 1
    return found, rejected, unsupported


def design_bodies(root):
    bodies = list(root.bRepBodies)
    for occurrence in root.allOccurrences:
        # Proxy bodies preserve the assembly context for viewport selection.
        bodies.extend(list(occurrence.bRepBodies))
    return bodies


SETTINGS_PATH = os.path.join(os.path.expanduser('~'), '.borebridge', 'settings.json')


def load_settings():
    defaults = {'height_mm': 0.2, 'preview': False}
    try:
        with open(SETTINGS_PATH, encoding='utf-8') as f:
            saved = json.load(f)
        height = float(format(float(saved.get('height_mm', 0.2)), '.12g'))
        if 0.05 <= height <= 0.60:
            defaults['height_mm'] = height
        if isinstance(saved.get('preview'), bool):
            defaults['preview'] = saved['preview']
    except Exception:
        pass
    return defaults


def save_settings(height, preview):
    try:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        tmp = SETTINGS_PATH + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'height_mm': float(format(height*10, '.12g')), 'preview': bool(preview)}, f)
        os.replace(tmp, SETTINGS_PATH)
    except Exception:
        # An unwritable settings folder must not affect model edits.
        pass


def _mode(inputs):
    return inputs.itemById('mode').selectedItem.index


def _scan_summary(found, added, rejected, unsupported):
    if not found:
        lines = ['<b>No compatible holes found</b>']
    else:
        lines = [f'<b>{found} {"hole" if found == 1 else "holes"} found</b>']
    if added != found:
        lines.append(f'{found-added} not selected')
    if rejected:
        lines.append(f'{rejected} other {"face" if rejected == 1 else "faces"} ignored')
    if unsupported:
        lines.append(f'{unsupported} {"body" if unsupported == 1 else "bodies"} skipped')
    return '<br />'.join(lines), max(2, len(lines)+1)


def _set_scan_status(status, text, rows=2):
    status.formattedText = text
    status.numRows = rows


def _reset_results(inputs):
    inputs.itemById('bores').clearSelection()
    _set_scan_status(inputs.itemById('status'), 'Ready to scan')


class InputChanged(adsk.core.InputChangedEventHandler):
    def __init__(self):
        super().__init__()
        self.busy = False

    def notify(self, args):
        if self.busy:
            return
        self.busy = True
        try:
            inputs = args.inputs
            key = args.input.id
            mode = _mode(inputs)
            faces = inputs.itemById('bores')
            bodies = inputs.itemById('bodies')
            scan = inputs.itemById('scan')
            status = inputs.itemById('status')
            if key == 'mode':
                _reset_results(inputs)
                bodies.isVisible = mode == 1
                scan.isVisible = mode != 0
                status.isVisible = mode != 0
                if mode == 1:
                    bodies.hasFocus = True
                else:
                    faces.hasFocus = True
            elif key == 'bodies' and mode != 0:
                _reset_results(inputs)
            elif key == 'scan' and mode != 0:
                _reset_results(inputs)
                height = inputs.itemById('height')
                if not height.isValidExpression or not 0.005 <= height.value <= 0.06:
                    _set_scan_status(status, 'Layer height: 0.05–0.60 mm', 2)
                    return
                design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
                if not design:
                    _set_scan_status(status, 'Open a Fusion design')
                    return
                root = design.rootComponent
                targets = ([bodies.selection(i).entity for i in range(bodies.selectionCount)]
                           if mode == 1 else list(root.bRepBodies) if mode == 2 else design_bodies(root))
                if not targets:
                    _set_scan_status(status, 'Select a solid body')
                    return
                candidates, rejected, unsupported = scan_bodies(targets, root, height.value)
                faces.hasFocus = True
                added = sum(1 for face in candidates if faces.addSelection(face))
                summary, rows = _scan_summary(len(candidates), added, rejected, unsupported)
                _set_scan_status(status, summary, rows)
        except Exception:
            _ui().messageBox(traceback.format_exc(), 'BoreBridge detection error')
        finally:
            self.busy = False


class CommandCreated(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            command = args.command
            # A different command must not implicitly commit a preview.
            command.isExecutedWhenPreEmpted = False
            inputs = command.commandInputs
            settings = load_settings()
            mode = inputs.addDropDownCommandInput('mode', 'Method',
                adsk.core.DropDownStyles.TextListDropDownStyle)
            mode.listItems.add('Manual faces', True)
            mode.listItems.add('Detect on selected bodies', False)
            mode.listItems.add('Detect all root bodies', False)
            mode.listItems.add('Detect entire design', False)
            mode.tooltip = 'Choose which bodies or faces to scan'
            mode.tooltipDescription = 'Local Z-axis counterbores only. Linked and shared components are skipped.'
            bodies = inputs.addSelectionInput('bodies', 'Bodies', 'Select solid bodies to scan')
            bodies.addSelectionFilter('SolidBodies')
            bodies.setSelectionLimits(0, 0)
            bodies.isVisible = False
            scan = inputs.addBoolValueInput('scan', 'Scan', False, '', True)
            scan.tooltip = 'Find compatible counterbores'
            scan.tooltipDescription = 'Review the highlighted faces before converting.'
            scan.isVisible = False
            selection = inputs.addSelectionInput(
                'bores', 'Hole faces', 'Select or deselect counterbore seating faces.')
            selection.addSelectionFilter('PlanarFaces')
            selection.setSelectionLimits(0, 0)
            selection.tooltip = 'Select counterbore seating faces'
            selection.tooltipDescription = 'Ctrl-click to remove unwanted faces from the selection.'
            status = inputs.addTextBoxCommandInput('status', 'Results',
                'Ready to scan', 2, True)
            status.isVisible = False
            status.tooltip = 'Results of the most recent scan'
            height_input = inputs.addValueInput('height', 'Layer height', 'mm',
                                 adsk.core.ValueInput.createByString(f'{settings["height_mm"]:.12g} mm'))
            height_input.tooltip = 'Match your fixed slicer layer height (0.05–0.60 mm)'
            preview_input = inputs.addBoolValueInput('preview', 'Live preview', True, '', settings['preview'])
            preview_input.tooltip = 'Preview geometry before applying'
            preview_input.tooltipDescription = 'Disable preview for faster selection on large models.'
            help_input = inputs.addTextBoxCommandInput('help', '', '', 2, True)
            help_input.formattedText = '<b>Print:</b> Larger opening down.<br />Match the slicer layer height.'
            help_input.tooltip = 'Printing guidance'
            help_input.tooltipDescription = 'Supports are not needed for a correctly sliced transition. Verify the toolpaths. Local Z-axis only; linked and shared components are skipped.'
            for event, handler in [(command.execute, Execute()),
                                   (command.executePreview, ExecutePreview()),
                                   (command.validateInputs, Validate()),
                                   (command.inputChanged, InputChanged()),
                                   (command.destroy, Destroy())]:
                event.add(handler)
                _command_handlers.append(handler)
        except Exception:
            _ui().messageBox(traceback.format_exc(), 'BoreBridge')


class Validate(adsk.core.ValidateInputsEventHandler):
    def notify(self, args):
        try:
            inputs = args.inputs
            height = inputs.itemById('height')
            selection = inputs.itemById('bores')
            args.areInputsValid = (selection.selectionCount > 0 and
                                   height.isValidExpression and
                                   0.005 <= height.value <= 0.06)
        except Exception:
            args.areInputsValid = False


class ExecutePreview(adsk.core.CommandEventHandler):
    def notify(self, args):
        # Fusion automatically discards the previous preview transaction.
        # Always rebuild the final geometry in Execute, to preserve the
        # completion report and never commit an incomplete preview.
        args.isValidResult = False
        try:
            inputs = adsk.core.Command.cast(args.firingEvent.sender).commandInputs
            if not inputs.itemById('preview').value:
                return
            height = inputs.itemById('height')
            if not height.isValidExpression or not 0.005 <= height.value <= 0.06:
                return
            selection = inputs.itemById('bores')
            entities = [selection.selection(i).entity for i in range(selection.selectionCount)]
            if entities:
                convert_batch(entities, height.value, preview=True)
        except Exception:
            # No blocking error dialog on each selection/height change.
            adsk.core.Application.get().log('BoreBridge preview: ' + traceback.format_exc())


class Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            inputs = adsk.core.Command.cast(args.firingEvent.sender).commandInputs
            selection = inputs.itemById('bores')
            height = inputs.itemById('height')
            if not height.isValidExpression or not 0.005 <= height.value <= 0.06:
                _ui().messageBox('Enter a layer height between 0.05 and 0.60 mm.', 'BoreBridge')
                return
            entities = [selection.selection(i).entity for i in range(selection.selectionCount)]
            if convert_batch(entities, height.value):
                save_settings(height.value, inputs.itemById('preview').value)
        except Exception as exc:
            args.executeFailed = True
            args.executeFailedMessage = str(exc)
            adsk.core.Application.get().log(traceback.format_exc())


class Destroy(adsk.core.CommandEventHandler):
    def notify(self, args):
        _command_handlers.clear()


def run(context):
    ui = _ui()
    try:
        panel = _panel(ui)
        if not panel:
            raise RuntimeError('Fusion Utilities > Add-ins panel not found.')
        definition = ui.commandDefinitions.itemById(CMD_ID)
        if not definition:
            definition = ui.commandDefinitions.addButtonDefinition(
                CMD_ID, 'BoreBridge', 'Convert counterbores for supportless FDM printing',
                os.path.join(os.path.dirname(__file__), 'resources'))
        handler = CommandCreated()
        definition.commandCreated.add(handler)
        _handlers.append(handler)
        control = panel.controls.itemById(CMD_ID)
        if not control:
            control = panel.controls.addCommand(definition)
        control.isPromotedByDefault = True
        control.isPromoted = True
    except Exception:
        ui.messageBox(traceback.format_exc(), 'BoreBridge startup error')


def stop(context):
    ui = _ui()
    try:
        panel = _panel(ui)
        if panel:
            control = panel.controls.itemById(CMD_ID)
            if control:
                control.deleteMe()
        definition = ui.commandDefinitions.itemById(CMD_ID)
        if definition:
            definition.deleteMe()
        _command_handlers.clear()
        _handlers.clear()
    except Exception:
        ui.messageBox(traceback.format_exc(), 'BoreBridge shutdown error')
