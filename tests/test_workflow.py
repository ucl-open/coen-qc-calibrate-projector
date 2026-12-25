"""src\\main.bonsai (the gamma) and src\\mesh.bonsai (the mesh mapping) against the lab's rules for a workflow's hardware
(coen_rigs.rigs.workflow_lint): the lab's device pieces, never a board opened by hand (Pip, 16 Nov 2026), and each
one's output file."""

from pathlib import Path

import pytest
from coen_rigs.rigs import workflow_lint as lint

ROOT = Path(__file__).parents[1]
W, XSI = lint.W, lint.XSI


WORKFLOWS = {"main.bonsai": "CalibrationReady", "mesh.bonsai": "DisplayReady"}
LAUNCH = {"ConfigRoot", "SubjectId", "SessionId", "LaunchId", "DisplayDevice"}


@pytest.fixture(scope="module", params=WORKFLOWS)
def wf(request):
    return lint.Workflow(ROOT, request.param)


@pytest.fixture(scope="module")
def mesh():
    return lint.Workflow(ROOT, "mesh.bonsai")


def test_every_workflow_in_src_is_checked():
    # scripts\check-workflow.ps1 checks every src\*.bonsai; these tests name each one.
    assert sorted(p.name for p in (ROOT / "src").glob("*.bonsai")) == sorted(WORKFLOWS)


def test_the_hardware_is_the_lab_pieces(wf):
    # Ready also waits for the workflow's own stage (ReadyGate's WorkflowStages): the gamma's photodiode's first reading,
    # the mesh's first frame drawn.
    assert lint.hardware_problems(wf) == []
    assert dict(lint.hardware(wf))[lint.READY_GATE]["WorkflowStages"] == WORKFLOWS[wf.file]


def test_the_devices_it_drives(wf):
    assert lint.required_devices(wf) == [("BehaviorBoard-Main", "behaviorBoard")]


def test_no_board_opened_by_hand(wf):
    assert lint.hand_opened_devices(wf) == []


def test_no_shared_mapping(wf):
    # The ramp's level reached DrawQuad's colour through an Item1 that Format and Measure shared.
    assert lint.shared_mapping_problems(wf.root) == []


def test_every_announcer_never_completes(wf):
    assert lint.ready_announcer_problems(wf.root) == []


def test_every_command_is_declared(wf):
    assert lint.undeclared_commands(wf) == [] and lint.declared_twice(wf) == []


def test_no_experiment_folder(wf):
    # NoExperimentFolder's PathPrefix is never published, so no piece's log starts.
    assert lint.no_experiment_folder_problems(wf) == []


def test_no_launch_property_but_the_lab_ones(wf):
    # The board piece reads rig.yml's port itself, so app-rig-control gives no PortName.
    top = lint.nodes_and_edges(lint.child(wf.root, W + "Workflow"))[0]
    names = {p.get("DisplayName") or p.get("Name") for n in top if n.get(XSI) == "ExternalizedMapping" for p in n.iter(W + "Property")}
    own = {"main.bonsai": {"Levels"}, "mesh.bonsai": {"Azimuths", "ElevationRows", "AzimuthSpan"}}
    assert names == LAUNCH | own[wf.file]


def test_the_ramp_file_keeps_its_columns():
    text = lint.Workflow(ROOT).text
    assert "new(Item1 as level, Item2 as reading)" in text
    assert "{0}\\calibration\\Projector-GammaRamp.csv" in text


def test_the_mesh_file_keeps_its_columns(mesh):
    # app-rig-control reads point,x,y,azimuth,elevation and keeps the last row of each point.
    assert "new(SavedPoint as point, X as x, Y as y, SavedAzimuth as azimuth, SavedElevation as elevation)" in mesh.text
    assert "{0}\\calibration\\Projector-MeshPoints.csv" in mesh.text
    assert mesh.text.count("orl:CsvWriter") == 1 and "<io:Overwrite>true</io:Overwrite>" in mesh.text


def test_the_mesh_grid_is_the_domes_marks_checked_at_start(mesh):
    # app-rig-control's contract: 7 azimuths over -135 to 135, in rows at the domes' marks, which are not evenly spaced
    # (-22.5 0 15 30 60 82.5, as av-dome's fit script has them; 23 Dec 2026). The grid is read once at Start in
    # MeshMapping, and reaches the run (Points) only through GridOk into MeshGrid; GridProblem stops the workflow with
    # its message (ThrowError), so text that makes no grid never names a target. The grid's arithmetic is Bonsai's
    # expression scripting: only a Bonsai run tests it (the handoff's headless run).
    nodes = {n.findtext(W + "Name"): n for n in mesh.root.iter(W + "Expression")}
    inner, edges = lint.scope(nodes["MeshMapping"])
    defaults, properties = {}, []
    for a, b, _ in edges:
        if inner[a].get(XSI) == "ExternalizedMapping":
            (p,) = inner[a].iter(W + "Property")
            defaults[p.get("DisplayName")] = inner[b].find(W + "Combinator").findtext(W + "Value")
            properties.append(b)
    assert defaults == {"Azimuths": "7", "ElevationRows": "-22.5 0 15 30 60 82.5", "AzimuthSpan": "270"}
    named = {n.findtext(W + "Name"): i for i, n in enumerate(inner)}
    (throw,) = [i for i, n in enumerate(inner) if n.find(W + "Combinator") is not None and n.find(W + "Combinator").get(XSI).endswith(":ThrowError")]
    grid = named["MeshGrid"]
    assert inner[grid].get(XSI) == "rx:AsyncSubject"
    assert set(properties) <= lint.upstream(edges, throw) & lint.upstream(edges, grid)
    assert named["GridProblem"] in lint.upstream(edges, throw) and named["GridProblem"] not in lint.upstream(edges, grid)
    assert named["GridOk"] in lint.upstream(edges, grid) and named["GridOk"] not in lint.upstream(edges, throw)
    assert grid < named["Points"]
    # app-rig-control's mesh_grid fits no mesh to fewer than 3 elevations or 3 azimuths: such a grid is refused at Start.
    check = "".join(inner[named["CheckGrid"]].itertext())
    assert "Azimuths < 3 ?" in check and "Rows.Length < 3 ?" in check
    assert "!(AzimuthSpan > 0.0) ?" in check  # 0, a negative span or NaN: no marks to spread
    described = {p.get("Name"): p.get("Description") for p in mesh.root.iter(W + "Property") if p.get("Description")}
    assert "at least three rows" in described["ElevationRows"] and "at least 3" in described["Azimuths"]
    assert "0 or less stops" in described["AzimuthSpan"]
    points, point_edges = lint.scope(nodes["Points"])
    (targets,) = [i for i, n in enumerate(points) if n.findtext(W + "Name") == "Targets"]
    feeding = {points[i].findtext(W + "Name") for i in lint.upstream(point_edges, targets) if points[i].get(XSI) == "SubscribeSubject"}
    assert "MeshGrid" in feeding
    assert not [n for n in points if n.get(XSI) == "ExternalizedMapping"]


def test_the_mesh_metrics_and_keys(mesh):
    assert "<orcl:Name>target</orcl:Name>" in mesh.text and "<orcl:Name>points</orcl:Name>" in mesh.text
    assert "Point {0} of {1}: Azimuth {2:0.##}°, Elevation {3:0.##}°" in mesh.text
    keys = [f.text for f in mesh.root.iter("{clr-namespace:Bonsai.Windows.Input;assembly=Bonsai.Windows.Input}Filter")]
    assert sorted(k for k in keys if k != "ShiftKey") == ["Back", "Down", "Left", "Right", "Space", "Up"]


def test_the_mesh_commands_are_steps_of_the_run(mesh):
    # The keys reach only the rig PC, so the Calibrations page sends the same steps as commands (Move, Save, Back):
    # each taken in Initialization onto a subject that the Points run subscribes, upstream of its Step scan, so a
    # command acts only from Go to the last save, as a key does.
    control = "{clr-namespace:CoenRigs.Control;assembly=CoenRigs.Control}"
    nodes = {n.findtext(W + "Name"): n for n in mesh.root.iter(W + "Expression")}
    init, init_edges = lint.scope(nodes["Initialization"])
    taken = {}
    for a, b, _ in init_edges:
        combinator = init[a].find(W + "Combinator")
        if combinator is not None and combinator.get(XSI) == "orcl:OnCommand" and init[b].get(XSI) == "rx:PublishSubject":
            taken[combinator.findtext(control + "Name")] = init[b].findtext(W + "Name")
    assert sorted(taken) == ["Back", "Move", "Save"]
    points, edges = lint.scope(nodes["Points"])
    (step,) = [i for i, n in enumerate(points) if n.findtext(W + "Name") == "Step"]
    feeding = {points[i].findtext(W + "Name") for i in lint.upstream(edges, step) if points[i].get(XSI) == "SubscribeSubject"}
    assert set(taken.values()) <= feeding


def test_live_view_is_last_and_fed_by_nothing(wf):
    assert lint.live_view_problems(wf) == []


def test_the_launch_id_reaches_the_controller(wf):
    assert lint.launch_id_problems(wf) == []


def test_read_lab_rig_and_no_experiment_folder_are_top_level(wf):
    # As in the preflights and the tasks: ConfigRoot's mapping feeds ReadLabRig, then NoExperimentFolder, first of all.
    nodes, edges = lint.nodes_and_edges(lint.child(wf.root, W + "Workflow"))
    assert [n.get("Path") for n in nodes[1:3]] == [lint.READ_LAB_RIG, lint.NO_EXPERIMENT_FOLDER]
    assert [p.get("Name") for p in nodes[0].iter(W + "Property")] == ["ConfigRoot"] and (0, 1) in [e[:2] for e in edges]


def test_a_stop_ends_headless_bonsai(wf):
    # The full-screen window's teardown held up would keep Bonsai running until the agent's kill: CoenRigs.Control's
    # EndAfterStop ends it 2 s after the stop.
    assert wf.text.count("orcl:EndAfterStop") == 1

def test_the_projector_window_is_in_hardware(wf):
    # As the domes' DomeHardware has the projector: RawProjectorDisplay inside Hardware, its DisplayDevice mapped down
    # from the top level.
    nodes, _ = lint.nodes_and_edges(lint.child(wf.root, W + "Workflow"))
    assert "CoenRigs.Vision:RawProjectorDisplay.bonsai" not in [n.get("Path") for n in nodes]
    hardware = next(n for n in nodes if n.findtext(W + "Name") == "Hardware")
    inner, edges = lint.nodes_and_edges(hardware.find(W + "Workflow"))
    (display,) = [i for i, n in enumerate(inner) if n.get("Path") == "CoenRigs.Vision:RawProjectorDisplay.bonsai"]
    (mapping,) = [a for a, b, _ in edges if b == display]
    assert [p.get("Name") for p in inner[mapping].iter(W + "Property")] == ["DisplayDevice"]
