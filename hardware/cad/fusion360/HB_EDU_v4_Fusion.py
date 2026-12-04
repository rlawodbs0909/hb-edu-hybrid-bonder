"""HB-EDU v4 hybrid bonding training cell - Fusion API script. Builds the three tools on one lab bench:
A die-prep station (SRD, RF plasma chamber, goniometer), B flip-chip bonder (carrier indexer, Bernoulli flipper,
gantry bond head, alignment stage, IR), C N2 batch oven, and the two N2 transfer pods. Generated from
hardware/cad/hbedu_v4_cad.py by gen_fusion.py. One component per module, in mm, in a new Fusion design.
Run from UTILITIES > ADD-INS > Scripts and Add-Ins."""
import adsk.core, adsk.fusion, traceback

# [module, body name, kind, rgb, ...geometry in mm]
#   box : center, size(x,y,z), length direction, width direction
#   cyl : base point, top point, radius
#   tube: base point, top point, outer radius, inner radius, cut start, cut end
PARTS = [
    ["01_Bench_Bonder_Base", "Lab_Bench_Top_2700x620", "box", [242, 244, 247], [-50.0, 0.0, -95.0], [2700.0, 620.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_1F", "box", [108, 116, 128], [-1350.0, -270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_1B", "box", [108, 116, 128], [-1350.0, 270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_2F", "box", [108, 116, 128], [-450.0, -270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_2B", "box", [108, 116, 128], [-450.0, 270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_3F", "box", [108, 116, 128], [450.0, -270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_3B", "box", [108, 116, 128], [450.0, 270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_4F", "box", [108, 116, 128], [1250.0, -270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Lab_Bench_Leg_4B", "box", [108, 116, 128], [1250.0, 270.0, -460.0], [40.0, 40.0, 700.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Granite_Base_640x520x50", "box", [47, 51, 57], [0.0, 0.0, -25.0], [640.0, 520.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Isolator_1", "cyl", [34, 37, 42], [-270.0, -210.0, -80.0], [-270.0, -210.0, -50.0], 25],
    ["01_Bench_Bonder_Base", "Isolator_2", "cyl", [34, 37, 42], [270.0, -210.0, -80.0], [270.0, -210.0, -50.0], 25],
    ["01_Bench_Bonder_Base", "Isolator_3", "cyl", [34, 37, 42], [-270.0, 210.0, -80.0], [-270.0, 210.0, -50.0], 25],
    ["01_Bench_Bonder_Base", "Isolator_4", "cyl", [34, 37, 42], [270.0, 210.0, -80.0], [270.0, 210.0, -50.0], 25],
    ["01_Bench_Bonder_Base", "Profile_Post_1_20x20", "box", [198, 204, 212], [-300.0, -240.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Post_2_20x20", "box", [198, 204, 212], [300.0, -240.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Post_3_20x20", "box", [198, 204, 212], [-300.0, 240.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Post_4_20x20", "box", [198, 204, 212], [300.0, 240.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Top_Front", "box", [198, 204, 212], [0.0, -240.0, 450.0], [620.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Top_Back", "box", [198, 204, 212], [0.0, 240.0, 450.0], [620.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Top_Left", "box", [198, 204, 212], [-300.0, 0.0, 450.0], [20.0, 500.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Top_Right", "box", [198, 204, 212], [300.0, 0.0, 450.0], [20.0, 500.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Bottom_Front", "box", [198, 204, 212], [0.0, -240.0, 10.0], [620.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Bottom_Back", "box", [198, 204, 212], [0.0, 240.0, 10.0], [620.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Bottom_Left", "box", [198, 204, 212], [-300.0, 0.0, 10.0], [20.0, 500.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Bench_Bonder_Base", "Profile_Bottom_Right", "box", [198, 204, 212], [300.0, 0.0, 10.0], [20.0, 500.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "PC_Panel_Back_t4", "box", [210, 234, 255], [0.0, 240.0, 230.0], [580.0, 4.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "PC_Panel_Left_t4", "box", [210, 234, 255], [-300.0, 0.0, 230.0], [4.0, 460.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "PC_Panel_Right_t4", "box", [210, 234, 255], [300.0, 0.0, 230.0], [4.0, 460.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "PC_Door_Front_t4", "box", [210, 234, 255], [0.0, -240.0, 230.0], [580.0, 4.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "Door_Handle", "box", [198, 204, 212], [250.0, -245.0, 230.0], [6.0, 5.0, 80.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "Carrier_Load_Hatch_Frame", "box", [108, 116, 128], [-150.0, -241.0, 40.0], [130.0, 6.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "HEPA_FFU_Housing", "box", [242, 244, 247], [0.0, 0.0, 485.0], [640.0, 520.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "FFU_Fan_Motor", "box", [242, 244, 247], [0.0, 0.0, 530.0], [220.0, 160.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "Ionizer_Bar", "box", [30, 35, 43], [0.0, -215.0, 430.0], [560.0, 12.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Bonder_Mini_Environment", "Signal_Tower_Pole", "cyl", [198, 204, 212], [280.0, -215.0, 510.0], [280.0, -215.0, 530.0], 6],
    ["02_Bonder_Mini_Environment", "Signal_Tower_Green", "cyl", [29, 143, 74], [280.0, -215.0, 530.0], [280.0, -215.0, 545.0], 9],
    ["02_Bonder_Mini_Environment", "Signal_Tower_Yellow", "cyl", [156, 122, 18], [280.0, -215.0, 545.0], [280.0, -215.0, 560.0], 9],
    ["02_Bonder_Mini_Environment", "Signal_Tower_Red", "cyl", [122, 29, 29], [280.0, -215.0, 560.0], [280.0, -215.0, 575.0], 9],
    ["03_Die_Supply_Flipper", "Indexer_Base", "box", [108, 116, 128], [-150.0, -130.0, 5.0], [170.0, 170.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Indexer_XY_Table", "box", [198, 204, 212], [-150.0, -130.0, 16.0], [150.0, 150.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Carrier_Vacuum_Chuck", "cyl", [240, 238, 232], [-150.0, -130.0, 22.0], [-150.0, -130.0, 34.0], 52],
    ["03_Die_Supply_Flipper", "Die_Carrier_Wafer_100mm", "cyl", [74, 86, 112], [-150.0, -130.0, 34.0], [-150.0, -130.0, 34.525], 50],
    ["03_Die_Supply_Flipper", "Test_Die_20x20_FaceUp_Active", "box", [90, 72, 200], [-150.0, -130.0, 34.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Carrier_Die_1", "box", [74, 86, 112], [-126.0, -130.0, 34.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Carrier_Die_2", "box", [74, 86, 112], [-174.0, -106.0, 34.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Carrier_Die_3", "box", [74, 86, 112], [-150.0, -106.0, 34.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Carrier_Die_4", "box", [74, 86, 112], [-126.0, -106.0, 34.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Flipper_Post", "box", [108, 116, 128], [-90.0, -225.0, 15.0], [20.0, 20.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Flipper_Rotary_Actuator", "box", [30, 35, 43], [-90.0, -212.0, 46.0], [30.0, 30.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Flipper_Shaft", "cyl", [226, 230, 234], [-90.0, -197.0, 46.0], [-90.0, -136.0, 46.0], 5],
    ["03_Die_Supply_Flipper", "Bernoulli_Pad", "cyl", [226, 230, 234], [-150.0, -130.0, 35.575], [-150.0, -130.0, 39.575], 12],
    ["03_Die_Supply_Flipper", "Bernoulli_Edge_Pin_1", "cyl", [30, 35, 43], [-161.5, -130.0, 34.675], [-161.5, -130.0, 35.875], 1.0],
    ["03_Die_Supply_Flipper", "Bernoulli_Edge_Pin_2", "cyl", [30, 35, 43], [-138.5, -130.0, 34.675], [-138.5, -130.0, 35.875], 1.0],
    ["03_Die_Supply_Flipper", "Bernoulli_Edge_Pin_3", "cyl", [30, 35, 43], [-150.0, -141.5, 34.675], [-150.0, -141.5, 35.875], 1.0],
    ["03_Die_Supply_Flipper", "Bernoulli_Edge_Pin_4", "cyl", [30, 35, 43], [-150.0, -118.5, 34.675], [-150.0, -118.5, 35.875], 1.0],
    ["03_Die_Supply_Flipper", "Bernoulli_Pad_Holder", "box", [108, 116, 128], [-150.0, -130.0, 41.575], [26.0, 26.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Flipper_Arm", "box", [198, 204, 212], [-120.0, -130.0, 46.575], [64.0, 12.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Die_Supply_Flipper", "Flipper_Hub", "cyl", [108, 116, 128], [-90.0, -138.0, 46.0], [-90.0, -122.0, 46.0], 8],
    ["03_Die_Supply_Flipper", "Reject_Bin", "box", [43, 48, 56], [140.0, -130.0, 15.0], [50.0, 50.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Guide_L", "box", [226, 230, 234], [-270.0, 0.0, 5.0], [15.0, 440.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Motor_Track_L", "box", [30, 35, 43], [-248.0, 0.0, 7.0], [10.0, 420.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Carriage_L", "box", [108, 116, 128], [-270.0, 146.5, 16.0], [30.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Pillar_L", "box", [198, 204, 212], [-270.0, 146.5, 166.0], [40.0, 60.0, 288.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Guide_R", "box", [226, 230, 234], [270.0, 0.0, 5.0], [15.0, 440.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Motor_Track_R", "box", [30, 35, 43], [248.0, 0.0, 7.0], [10.0, 420.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Carriage_R", "box", [108, 116, 128], [270.0, 146.5, 16.0], [30.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Pillar_R", "box", [198, 204, 212], [270.0, 146.5, 166.0], [40.0, 60.0, 288.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Beam", "box", [198, 204, 212], [0.0, 146.5, 340.0], [580.0, 50.0, 60.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Linear_Guide", "box", [226, 230, 234], [0.0, 118.5, 352.0], [540.0, 6.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Linear_Motor_Track", "box", [30, 35, 43], [0.0, 118.5, 328.0], [520.0, 6.0, 16.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Carriage_Plate", "box", [108, 116, 128], [0.0, 110.5, 340.0], [110.0, 10.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Z_Axis_Body", "box", [30, 35, 43], [0.0, 97.5, 300.0], [50.0, 16.0, 200.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Z_Slide_Plate", "box", [108, 116, 128], [0.0, 85.5, 280.0], [44.0, 8.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "BondHead_Top_Plate", "box", [198, 204, 212], [0.0, 60.0, 281.25], [43.0, 43.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "BondHead_VCM", "cyl", [30, 35, 43], [0.0, 60.0, 242.75], [0.0, 60.0, 278.75], 18],
    ["04_Gantry_BondHead", "BondHead_VCM_Coil", "cyl", [199, 123, 68], [0.0, 60.0, 258.0], [0.0, 60.0, 263.0], 18.5],
    ["04_Gantry_BondHead", "BondHead_LoadCell_20N", "cyl", [42, 100, 200], [0.0, 60.0, 231.75], [0.0, 60.0, 242.75], 12],
    ["04_Gantry_BondHead", "BondHead_Gimbal", "cyl", [226, 230, 234], [0.0, 60.0, 219.75], [0.0, 60.0, 231.75], 7.5],
    ["04_Gantry_BondHead", "BondHead_Shank", "cyl", [226, 230, 234], [0.0, 60.0, 186.75], [0.0, 60.0, 219.75], 4.5],
    ["04_Gantry_BondHead", "BondHead_Backside_Vacuum_Collet", "box", [30, 35, 43], [0.0, 60.0, 183.75], [18.0, 18.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Cable_Chain_Y", "box", [30, 35, 43], [-200.0, 30.0, 427.5], [40.0, 300.0, 15.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Guide_L", "box", [226, 230, 234], [-69.0, 60.0, 3.5], [10.0, 224.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Guide_R", "box", [226, 230, 234], [69.0, 60.0, 3.5], [10.0, 224.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Carriage", "box", [198, 204, 212], [0.0, 60.0, 12.0], [206.0, 172.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Guide_F", "box", [226, 230, 234], [0.0, 0.0, 19.5], [198.0, 9.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Guide_B", "box", [226, 230, 234], [0.0, 120.0, 19.5], [198.0, 9.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Carriage", "box", [198, 204, 212], [0.0, 60.0, 26.5], [172.0, 155.0, 9.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Theta_Rotary_Stage", "cyl", [30, 35, 43], [0.0, 60.0, 31.0], [0.0, 60.0, 42.0], 67],
    ["05_Align_Stage", "Piezo_Flexure_Stage", "box", [47, 79, 143], [0.0, 60.0, 45.5], [129.0, 129.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Vacuum_Chuck_Ceramic", "cyl", [240, 238, 232], [0.0, 60.0, 49.0], [0.0, 60.0, 56.0], 47],
    ["05_Align_Stage", "Probe_Column", "box", [198, 204, 212], [-200.0, 100.0, 73.0], [22.0, 26.0, 146.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Rail_Arm", "box", [198, 204, 212], [-200.0, 80.0, 132.5], [12.0, 40.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Rail", "box", [226, 230, 234], [-174.0, 60.0, 132.5], [132.0, 10.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Hanger", "box", [108, 116, 128], [-230.0, 60.0, 124.0], [12.0, 12.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Body", "box", [242, 244, 247], [-170.0, 60.0, 112.0], [138.0, 22.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Optics", "box", [30, 35, 43], [-112.0, 60.0, 112.0], [31.0, 26.0, 17.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Lens_Up", "cyl", [16, 21, 28], [-112.0, 60.0, 120.5], [-112.0, 60.0, 127.5], 6],
    ["05_Align_Stage", "Probe_Lens_Down", "cyl", [16, 21, 28], [-112.0, 60.0, 103.5], [-112.0, 60.0, 96.5], 6],
    ["05_Align_Stage", "Target_Wafer_100mm", "cyl", [74, 86, 112], [0.0, 60.0, 56.0], [0.0, 60.0, 56.525], 50],
    ["05_Align_Stage", "Bonded_Die_1", "box", [74, 86, 112], [-24.0, 36.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Bonded_Die_2", "box", [74, 86, 112], [0.0, 36.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Bonded_Die_3", "box", [74, 86, 112], [24.0, 36.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Bonded_Die_4", "box", [74, 86, 112], [-24.0, 60.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_Base", "box", [108, 116, 128], [40.0, -130.0, 4.0], [60.0, 50.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_UpCamera", "box", [30, 35, 43], [40.0, -130.0, 23.0], [24.0, 24.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_UpLens", "cyl", [16, 21, 28], [40.0, -130.0, 38.0], [40.0, -130.0, 48.0], 8],
    ["06_Die_and_IR_Inspection", "DarkField_Laser_Post_L", "box", [198, 204, 212], [8.0, -130.0, 30.0], [6.0, 6.0, 52.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_Laser_L", "box", [30, 35, 43], [12.0, -130.0, 57.0], [20.0, 8.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_Laser_Post_R", "box", [198, 204, 212], [72.0, -130.0, 30.0], [6.0, 6.0, 52.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "DarkField_Laser_R", "box", [30, 35, 43], [68.0, -130.0, 57.0], [20.0, 8.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "IR_Camera_Arm_X", "box", [198, 204, 212], [-67.0, 110.5, 290.0], [40.0, 10.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "IR_Camera_Arm_Y", "box", [198, 204, 212], [-80.0, 85.0, 290.0], [12.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "IR_Camera_Body", "box", [30, 35, 43], [-80.0, 60.0, 262.5], [30.0, 30.0, 45.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "IR_Camera_Band", "box", [138, 28, 28], [-80.0, 60.0, 275.0], [31.0, 31.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_Die_and_IR_Inspection", "IR_Lens", "cyl", [30, 35, 43], [-80.0, 60.0, 220.0], [-80.0, 60.0, 240.0], 9],
    ["06_Die_and_IR_Inspection", "IR_Window_1300nm", "cyl", [42, 8, 8], [-80.0, 60.0, 218.0], [-80.0, 60.0, 220.0], 8],
    ["07_HMI", "HMI_Arm", "box", [198, 204, 212], [327.0, -237.0, 180.0], [55.0, 5.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["07_HMI", "HMI_Touch_Panel_7in", "box", [30, 35, 43], [365.0, -252.0, 180.0], [105.0, 8.0, 69.0], [0.9063, 0.4226, 0.0], [-0.4226, 0.9063, 0.0]],
    ["08_Die_Prep_Station", "Prep_Base_Plate", "box", [108, 116, 128], [-900.0, 0.0, -74.0], [620.0, 440.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Post_1", "box", [198, 204, 212], [-1200.0, -210.0, 142.0], [20.0, 20.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Post_2", "box", [198, 204, 212], [-600.0, -210.0, 142.0], [20.0, 20.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Post_3", "box", [198, 204, 212], [-1200.0, 210.0, 142.0], [20.0, 20.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Post_4", "box", [198, 204, 212], [-600.0, 210.0, 142.0], [20.0, 20.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Back_Panel", "box", [210, 234, 255], [-900.0, 210.0, 142.0], [580.0, 4.0, 400.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Hood_Top_Exhaust_Plenum", "box", [242, 244, 247], [-900.0, 0.0, 372.0], [620.0, 440.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_Exhaust_Duct", "cyl", [226, 230, 234], [-1050.0, 120.0, 392.0], [-1050.0, 120.0, 592.0], 45],
    ["08_Die_Prep_Station", "SRD_Motor", "cyl", [30, 35, 43], [-1070.0, -20.0, -68.0], [-1070.0, -20.0, -18.0], 40],
    ["08_Die_Prep_Station", "SRD_Bowl", "tube", [233, 237, 242], [-1070.0, -20.0, -68.0], [-1070.0, -20.0, 2.0], 90, 84, [-1070.0, -20.0, -68.5], [-1070.0, -20.0, 2.5]],
    ["08_Die_Prep_Station", "SRD_Spin_Chuck", "cyl", [240, 238, 232], [-1070.0, -20.0, -18.0], [-1070.0, -20.0, -10.0], 48],
    ["08_Die_Prep_Station", "Carrier_Next_Lot_100mm", "cyl", [74, 86, 112], [-1070.0, -20.0, -10.0], [-1070.0, -20.0, -9.475], 50],
    ["08_Die_Prep_Station", "Next_Lot_Die_1", "box", [74, 86, 112], [-1094.0, -44.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_2", "box", [74, 86, 112], [-1070.0, -44.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_3", "box", [74, 86, 112], [-1046.0, -44.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_4", "box", [74, 86, 112], [-1094.0, -20.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_5", "box", [74, 86, 112], [-1070.0, -20.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_6", "box", [74, 86, 112], [-1046.0, -20.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_7", "box", [74, 86, 112], [-1094.0, 4.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_8", "box", [74, 86, 112], [-1070.0, 4.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Next_Lot_Die_9", "box", [74, 86, 112], [-1046.0, 4.0, -9.1], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "SRD_DI_Nozzle_Arm", "box", [226, 230, 234], [-1020.0, -80.0, 30.0], [90.0, 10.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "SRD_DI_Nozzle", "cyl", [226, 230, 234], [-1064.0, -80.0, 16.0], [-1064.0, -80.0, 30.0], 3],
    ["08_Die_Prep_Station", "SRD_N2_Nozzle_Arm", "box", [226, 230, 234], [-1120.0, 40.0, 30.0], [90.0, 10.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "SRD_Arm_Column_L", "box", [198, 204, 212], [-975.0, -80.0, -13.0], [12.0, 12.0, 110.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "SRD_Arm_Column_R", "box", [198, 204, 212], [-1165.0, 40.0, -13.0], [12.0, 12.0, 110.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Plasma_Chamber_Body", "box", [242, 244, 247], [-840.0, 20.0, 27.0], [240.0, 240.0, 190.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Plasma_Chamber_Door", "box", [108, 116, 128], [-840.0, -103.0, 27.0], [160.0, 6.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Plasma_Chamber_Viewport", "cyl", [223, 240, 255], [-840.0, -106.0, 32.0], [-840.0, -110.0, 32.0], 35],
    ["08_Die_Prep_Station", "Plasma_RF_Controller", "box", [30, 35, 43], [-840.0, -70.0, 142.0], [240.0, 60.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Plasma_Vacuum_Pump", "box", [108, 116, 128], [-800.0, 270.0, -20.0], [160.0, 120.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Plasma_Vacuum_Line", "cyl", [226, 230, 234], [-800.0, 140.0, 60.0], [-800.0, 260.0, 60.0], 12],
    ["08_Die_Prep_Station", "Plasma_Gas_MFC_N2_O2", "box", [108, 116, 128], [-950.0, 150.0, -23.0], [80.0, 60.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Base", "box", [108, 116, 128], [-490.0, -110.0, -63.0], [190.0, 120.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Stage", "box", [198, 204, 212], [-490.0, -110.0, -52.0], [50.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Dispenser", "box", [198, 204, 212], [-490.0, -110.0, -3.0], [16.0, 16.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Needle", "cyl", [226, 230, 234], [-490.0, -110.0, -38.0], [-490.0, -110.0, -28.0], 1.0],
    ["08_Die_Prep_Station", "Goniometer_Column", "box", [198, 204, 212], [-490.0, -70.0, -13.0], [12.0, 12.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Backlight", "box", [242, 244, 247], [-560.0, -110.0, -38.0], [6.0, 40.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Camera", "box", [30, 35, 43], [-418.0, -110.0, -38.0], [30.0, 26.0, 26.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Goniometer_Lens", "cyl", [16, 21, 28], [-433.0, -110.0, -38.0], [-449.0, -110.0, -38.0], 7],
    ["08_Die_Prep_Station", "Monitor_Coupon_20x20", "box", [90, 72, 200], [-490.0, -110.0, -45.625], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Die_Prep_Station", "Prep_HMI_Panel", "box", [30, 35, 43], [-1130.0, -232.0, 80.0], [105.0, 8.0, 69.0], [0.9659, 0.2588, 0.0], [-0.2588, 0.9659, 0.0]],
    ["09_Anneal_Oven", "Oven_Body", "box", [242, 244, 247], [800.0, 20.0, 85.0], [380.0, 360.0, 330.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Door", "box", [108, 116, 128], [760.0, -164.0, 80.0], [260.0, 8.0, 230.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Door_Window", "box", [223, 240, 255], [760.0, -170.0, 90.0], [140.0, 4.0, 110.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Door_Handle", "box", [198, 204, 212], [875.0, -174.0, 80.0], [10.0, 10.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Control_Panel", "box", [30, 35, 43], [940.0, -162.0, 80.0], [80.0, 6.0, 230.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_N2_Flowmeter", "box", [223, 240, 255], [940.0, -170.0, 180.0], [24.0, 20.0, 80.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Exhaust", "cyl", [226, 230, 234], [900.0, 120.0, 250.0], [900.0, 120.0, 330.0], 25],
    ["09_Anneal_Oven", "Oven_Wafer_Cassette_5slot", "box", [43, 48, 56], [760.0, 20.0, 15.0], [120.0, 120.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Anneal_Oven", "Oven_Wafer_1", "cyl", [74, 86, 112], [760.0, 20.0, -20.0], [760.0, 20.0, -19.475], 50],
    ["09_Anneal_Oven", "Oven_Wafer_2", "cyl", [74, 86, 112], [760.0, 20.0, -5.0], [760.0, 20.0, -4.475], 50],
    ["09_Anneal_Oven", "Oven_Wafer_3", "cyl", [74, 86, 112], [760.0, 20.0, 10.0], [760.0, 20.0, 10.525], 50],
    ["09_Anneal_Oven", "Oven_Wafer_4", "cyl", [74, 86, 112], [760.0, 20.0, 25.0], [760.0, 20.0, 25.525], 50],
    ["09_Anneal_Oven", "Oven_Wafer_5", "cyl", [74, 86, 112], [760.0, 20.0, 40.0], [760.0, 20.0, 40.525], 50],
    ["09_Anneal_Oven", "Oven_Cooling_Shelf", "box", [108, 116, 128], [510.0, -60.0, -76.0], [160.0, 160.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Transfer_Pods", "Carrier_N2_Pod_Body", "box", [108, 116, 128], [-670.0, 120.0, -62.0], [140.0, 140.0, 36.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Transfer_Pods", "Carrier_N2_Pod_Lid", "box", [223, 240, 255], [-670.0, 120.0, -41.0], [144.0, 144.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Transfer_Pods", "Carrier_N2_Pod_N2_Valve", "cyl", [226, 230, 234], [-610.0, 60.0, -38.0], [-610.0, 60.0, -28.0], 5],
    ["10_Transfer_Pods", "Wafer_N2_Pod_Body", "box", [108, 116, 128], [510.0, 110.0, -62.0], [140.0, 140.0, 36.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Transfer_Pods", "Wafer_N2_Pod_Lid", "box", [223, 240, 255], [510.0, 110.0, -41.0], [144.0, 144.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Transfer_Pods", "Wafer_N2_Pod_N2_Valve", "cyl", [226, 230, 234], [570.0, 50.0, -38.0], [570.0, 50.0, -28.0], 5],
]

# ---------------------------------------------------------------- colours
# 'artifact' : the same colours as the HB-EDU 3D web model (default)
# 'module'   : every module (component) gets its own colour, parts inside it get lighter/darker shades
# 'material' : the simplified material colours stored in PARTS
COLOR_MODE = 'artifact'

ARTIFACT_COLORS = {
    "Lab_Bench_Top_2700x620": [242, 244, 247, "plastic"],
    "Lab_Bench_Leg_1F": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_1B": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_2F": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_2B": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_3F": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_3B": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_4F": [108, 116, 128, "metal"],
    "Lab_Bench_Leg_4B": [108, 116, 128, "metal"],
    "Granite_Base_640x520x50": [47, 51, 57, "plastic"],
    "Isolator_1": [34, 37, 42, "plastic"],
    "Isolator_2": [34, 37, 42, "plastic"],
    "Isolator_3": [34, 37, 42, "plastic"],
    "Isolator_4": [34, 37, 42, "plastic"],
    "Profile_Post_1_20x20": [198, 204, 212, "metal"],
    "Profile_Post_2_20x20": [198, 204, 212, "metal"],
    "Profile_Post_3_20x20": [198, 204, 212, "metal"],
    "Profile_Post_4_20x20": [198, 204, 212, "metal"],
    "Profile_Top_Front": [198, 204, 212, "metal"],
    "Profile_Top_Back": [198, 204, 212, "metal"],
    "Profile_Top_Left": [198, 204, 212, "metal"],
    "Profile_Top_Right": [198, 204, 212, "metal"],
    "Profile_Bottom_Front": [198, 204, 212, "metal"],
    "Profile_Bottom_Back": [198, 204, 212, "metal"],
    "Profile_Bottom_Left": [198, 204, 212, "metal"],
    "Profile_Bottom_Right": [198, 204, 212, "metal"],
    "PC_Panel_Back_t4": [210, 234, 255, "glass"],
    "PC_Panel_Left_t4": [210, 234, 255, "glass"],
    "PC_Panel_Right_t4": [210, 234, 255, "glass"],
    "PC_Door_Front_t4": [210, 234, 255, "glass"],
    "Door_Handle": [198, 204, 212, "metal"],
    "Carrier_Load_Hatch_Frame": [108, 116, 128, "metal"],
    "HEPA_FFU_Housing": [242, 244, 247, "plastic"],
    "FFU_Fan_Motor": [242, 244, 247, "plastic"],
    "Ionizer_Bar": [30, 35, 43, "plastic"],
    "Signal_Tower_Pole": [198, 204, 212, "metal"],
    "Signal_Tower_Green": [29, 143, 74, "plastic"],
    "Signal_Tower_Yellow": [156, 122, 18, "plastic"],
    "Signal_Tower_Red": [122, 29, 29, "plastic"],
    "Indexer_Base": [108, 116, 128, "metal"],
    "Indexer_XY_Table": [198, 204, 212, "metal"],
    "Carrier_Vacuum_Chuck": [240, 238, 232, "plastic"],
    "Die_Carrier_Wafer_100mm": [74, 86, 112, "plastic"],
    "Test_Die_20x20_FaceUp_Active": [90, 72, 200, "metal"],
    "Carrier_Die_1": [74, 86, 112, "plastic"],
    "Carrier_Die_2": [74, 86, 112, "plastic"],
    "Carrier_Die_3": [74, 86, 112, "plastic"],
    "Carrier_Die_4": [74, 86, 112, "plastic"],
    "Flipper_Post": [108, 116, 128, "metal"],
    "Flipper_Rotary_Actuator": [30, 35, 43, "plastic"],
    "Flipper_Shaft": [226, 230, 234, "metal"],
    "Bernoulli_Pad": [226, 230, 234, "metal"],
    "Bernoulli_Edge_Pin_1": [30, 35, 43, "plastic"],
    "Bernoulli_Edge_Pin_2": [30, 35, 43, "plastic"],
    "Bernoulli_Edge_Pin_3": [30, 35, 43, "plastic"],
    "Bernoulli_Edge_Pin_4": [30, 35, 43, "plastic"],
    "Bernoulli_Pad_Holder": [108, 116, 128, "metal"],
    "Flipper_Arm": [198, 204, 212, "metal"],
    "Flipper_Hub": [108, 116, 128, "metal"],
    "Reject_Bin": [43, 48, 56, "plastic"],
    "Y_Linear_Guide_L": [226, 230, 234, "metal"],
    "Y_Linear_Motor_Track_L": [30, 35, 43, "plastic"],
    "Gantry_Carriage_L": [108, 116, 128, "metal"],
    "Gantry_Pillar_L": [198, 204, 212, "metal"],
    "Y_Linear_Guide_R": [226, 230, 234, "metal"],
    "Y_Linear_Motor_Track_R": [30, 35, 43, "plastic"],
    "Gantry_Carriage_R": [108, 116, 128, "metal"],
    "Gantry_Pillar_R": [198, 204, 212, "metal"],
    "Gantry_Beam": [198, 204, 212, "metal"],
    "X_Linear_Guide": [226, 230, 234, "metal"],
    "X_Linear_Motor_Track": [30, 35, 43, "plastic"],
    "X_Carriage_Plate": [108, 116, 128, "metal"],
    "Z_Axis_Body": [30, 35, 43, "plastic"],
    "Z_Slide_Plate": [108, 116, 128, "metal"],
    "BondHead_Top_Plate": [198, 204, 212, "metal"],
    "BondHead_VCM": [30, 35, 43, "plastic"],
    "BondHead_VCM_Coil": [199, 123, 68, "metal"],
    "BondHead_LoadCell_20N": [42, 100, 200, "metal"],
    "BondHead_Gimbal": [226, 230, 234, "metal"],
    "BondHead_Shank": [226, 230, 234, "metal"],
    "BondHead_Backside_Vacuum_Collet": [30, 35, 43, "plastic"],
    "Cable_Chain_Y": [30, 35, 43, "plastic"],
    "Stage_Y_Guide_L": [226, 230, 234, "metal"],
    "Stage_Y_Guide_R": [226, 230, 234, "metal"],
    "Stage_Y_Carriage": [198, 204, 212, "metal"],
    "Stage_X_Guide_F": [226, 230, 234, "metal"],
    "Stage_X_Guide_B": [226, 230, 234, "metal"],
    "Stage_X_Carriage": [198, 204, 212, "metal"],
    "Theta_Rotary_Stage": [30, 35, 43, "plastic"],
    "Piezo_Flexure_Stage": [47, 79, 143, "metal"],
    "Vacuum_Chuck_Ceramic": [240, 238, 232, "plastic"],
    "Probe_Column": [198, 204, 212, "metal"],
    "Probe_Rail_Arm": [198, 204, 212, "metal"],
    "Probe_Rail": [226, 230, 234, "metal"],
    "Probe_Hanger": [108, 116, 128, "metal"],
    "Probe_Body": [242, 244, 247, "plastic"],
    "Probe_Optics": [30, 35, 43, "plastic"],
    "Probe_Lens_Up": [16, 21, 28, "plastic"],
    "Probe_Lens_Down": [16, 21, 28, "plastic"],
    "Target_Wafer_100mm": [74, 86, 112, "plastic"],
    "Bonded_Die_1": [74, 86, 112, "plastic"],
    "Bonded_Die_2": [74, 86, 112, "plastic"],
    "Bonded_Die_3": [74, 86, 112, "plastic"],
    "Bonded_Die_4": [74, 86, 112, "plastic"],
    "DarkField_Base": [108, 116, 128, "metal"],
    "DarkField_UpCamera": [30, 35, 43, "plastic"],
    "DarkField_UpLens": [16, 21, 28, "plastic"],
    "DarkField_Laser_Post_L": [198, 204, 212, "metal"],
    "DarkField_Laser_L": [30, 35, 43, "plastic"],
    "DarkField_Laser_Post_R": [198, 204, 212, "metal"],
    "DarkField_Laser_R": [30, 35, 43, "plastic"],
    "IR_Camera_Arm_X": [198, 204, 212, "metal"],
    "IR_Camera_Arm_Y": [198, 204, 212, "metal"],
    "IR_Camera_Body": [30, 35, 43, "plastic"],
    "IR_Camera_Band": [138, 28, 28, "plastic"],
    "IR_Lens": [30, 35, 43, "plastic"],
    "IR_Window_1300nm": [42, 8, 8, "plastic"],
    "HMI_Arm": [198, 204, 212, "metal"],
    "HMI_Touch_Panel_7in": [30, 35, 43, "plastic"],
    "Prep_Base_Plate": [108, 116, 128, "metal"],
    "Prep_Hood_Post_1": [198, 204, 212, "metal"],
    "Prep_Hood_Post_2": [198, 204, 212, "metal"],
    "Prep_Hood_Post_3": [198, 204, 212, "metal"],
    "Prep_Hood_Post_4": [198, 204, 212, "metal"],
    "Prep_Hood_Back_Panel": [210, 234, 255, "glass"],
    "Prep_Hood_Top_Exhaust_Plenum": [242, 244, 247, "plastic"],
    "Prep_Exhaust_Duct": [226, 230, 234, "metal"],
    "SRD_Motor": [30, 35, 43, "plastic"],
    "SRD_Bowl": [233, 237, 242, "plastic"],
    "SRD_Spin_Chuck": [240, 238, 232, "plastic"],
    "Carrier_Next_Lot_100mm": [74, 86, 112, "plastic"],
    "Next_Lot_Die_1": [74, 86, 112, "plastic"],
    "Next_Lot_Die_2": [74, 86, 112, "plastic"],
    "Next_Lot_Die_3": [74, 86, 112, "plastic"],
    "Next_Lot_Die_4": [74, 86, 112, "plastic"],
    "Next_Lot_Die_5": [74, 86, 112, "plastic"],
    "Next_Lot_Die_6": [74, 86, 112, "plastic"],
    "Next_Lot_Die_7": [74, 86, 112, "plastic"],
    "Next_Lot_Die_8": [74, 86, 112, "plastic"],
    "Next_Lot_Die_9": [74, 86, 112, "plastic"],
    "SRD_DI_Nozzle_Arm": [226, 230, 234, "metal"],
    "SRD_DI_Nozzle": [226, 230, 234, "metal"],
    "SRD_N2_Nozzle_Arm": [226, 230, 234, "metal"],
    "SRD_Arm_Column_L": [198, 204, 212, "metal"],
    "SRD_Arm_Column_R": [198, 204, 212, "metal"],
    "Plasma_Chamber_Body": [242, 244, 247, "plastic"],
    "Plasma_Chamber_Door": [108, 116, 128, "metal"],
    "Plasma_Chamber_Viewport": [223, 240, 255, "glass"],
    "Plasma_RF_Controller": [30, 35, 43, "plastic"],
    "Plasma_Vacuum_Pump": [108, 116, 128, "metal"],
    "Plasma_Vacuum_Line": [226, 230, 234, "metal"],
    "Plasma_Gas_MFC_N2_O2": [108, 116, 128, "metal"],
    "Goniometer_Base": [108, 116, 128, "metal"],
    "Goniometer_Stage": [198, 204, 212, "metal"],
    "Goniometer_Dispenser": [198, 204, 212, "metal"],
    "Goniometer_Needle": [226, 230, 234, "metal"],
    "Goniometer_Column": [198, 204, 212, "metal"],
    "Goniometer_Backlight": [242, 244, 247, "plastic"],
    "Goniometer_Camera": [30, 35, 43, "plastic"],
    "Goniometer_Lens": [16, 21, 28, "plastic"],
    "Monitor_Coupon_20x20": [90, 72, 200, "metal"],
    "Prep_HMI_Panel": [30, 35, 43, "plastic"],
    "Oven_Body": [242, 244, 247, "plastic"],
    "Oven_Door": [108, 116, 128, "metal"],
    "Oven_Door_Window": [223, 240, 255, "glass"],
    "Oven_Door_Handle": [198, 204, 212, "metal"],
    "Oven_Control_Panel": [30, 35, 43, "plastic"],
    "Oven_N2_Flowmeter": [223, 240, 255, "glass"],
    "Oven_Exhaust": [226, 230, 234, "metal"],
    "Oven_Wafer_Cassette_5slot": [43, 48, 56, "plastic"],
    "Oven_Wafer_1": [74, 86, 112, "plastic"],
    "Oven_Wafer_2": [74, 86, 112, "plastic"],
    "Oven_Wafer_3": [74, 86, 112, "plastic"],
    "Oven_Wafer_4": [74, 86, 112, "plastic"],
    "Oven_Wafer_5": [74, 86, 112, "plastic"],
    "Oven_Cooling_Shelf": [108, 116, 128, "metal"],
    "Carrier_N2_Pod_Body": [108, 116, 128, "metal"],
    "Carrier_N2_Pod_Lid": [223, 240, 255, "glass"],
    "Carrier_N2_Pod_N2_Valve": [226, 230, 234, "metal"],
    "Wafer_N2_Pod_Body": [108, 116, 128, "metal"],
    "Wafer_N2_Pod_Lid": [223, 240, 255, "glass"],
    "Wafer_N2_Pod_N2_Valve": [226, 230, 234, "metal"],
}

MODULE_COLORS = {
    '01_Bench_Bonder_Base': (110, 120, 135),
    '02_Bonder_Mini_Environment': (70, 165, 230),
    '03_Die_Supply_Flipper': (135, 90, 225),
    '04_Gantry_BondHead': (240, 140, 35),
    '05_Align_Stage': (30, 120, 200),
    '06_Die_and_IR_Inspection': (215, 55, 60),
    '07_HMI': (25, 165, 150),
    '08_Die_Prep_Station': (235, 195, 40),
    '09_Anneal_Oven': (200, 90, 160),
    '10_Transfer_Pods': (120, 175, 70),
}
SHADES = [1.0, 0.78, 1.18, 0.9, 1.08, 0.7]

APPEARANCE_LIBRARY_IDS = ['BA5EE55E-9982-449B-9D66-9F036540E140']          # Fusion Appearance Library
PREFERRED_BASES = {
    'plastic': ['Plastic - Glossy (White)', 'Paint - Enamel Glossy (White)', 'Plastic - Matte (White)',
                'Plastic - Matte (Yellow)', 'Paint - Enamel Glossy (Yellow)'],
    'metal':   ['Aluminum - Satin', 'Aluminum - Brushed', 'Steel - Satin', 'Aluminum - Polished',
                'Paint - Metallic (White)'],
    'glass':   ['Glass - Clear', 'Plastic - Translucent Glossy (Clear)', 'Glass - Light Color',
                'Plastic - Transparent (Clear)', 'Glass'],
}
KEYWORDS = {'plastic': ('plastic', 'paint'), 'metal': ('aluminum', 'steel', 'metal'), 'glass': ('glass', 'transparent', 'translucent')}
COLOR_PROP_IDS = ['opaque_albedo', 'metal_f0', 'generic_diffuse', 'layered_diffuse', 'transparent_color',
                  'glazing_transmittance_color']


def mm_pt(v):
    return adsk.core.Point3D.create(v[0] / 10.0, v[1] / 10.0, v[2] / 10.0)   # Fusion API uses cm


def shade(rgb, k):
    return tuple(max(0, min(255, int(round(c * k)))) for c in rgb)


def find_base_appearance(app, fallback, finish='plastic'):
    """Pick a library appearance of the given finish whose colour we can overwrite."""
    libs = []
    for lid in APPEARANCE_LIBRARY_IDS:
        try:
            lib = app.materialLibraries.itemById(lid)
            if lib: libs.append(lib)
        except Exception:
            pass
    try:
        for i in range(app.materialLibraries.count):
            lib = app.materialLibraries.item(i)
            if lib not in libs: libs.append(lib)
    except Exception:
        pass
    for lib in libs:
        try:
            for nm in PREFERRED_BASES[finish]:
                a = lib.appearances.itemByName(nm)
                if a: return a
        except Exception:
            pass
    for lib in libs:
        try:
            for i in range(lib.appearances.count):
                a = lib.appearances.item(i)
                if any(w in a.name.lower() for w in KEYWORDS[finish]):
                    return a
        except Exception:
            pass
    return fallback            # last resort: the default appearance of the first body


def set_colour(appearance, rgb):
    props = appearance.appearanceProperties
    colour = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
    for pid in COLOR_PROP_IDS:
        try:
            cp = adsk.core.ColorProperty.cast(props.itemById(pid))
            if cp:
                cp.value = colour
                return True
        except Exception:
            pass
    for i in range(props.count):
        cp = adsk.core.ColorProperty.cast(props.item(i))
        if cp:
            try:
                cp.value = colour
                return True
            except Exception:
                pass
    return False


def make_appearance(design, base, rgb, cache, finish='plastic'):
    key = (tuple(rgb), finish)
    if key in cache:
        return cache[key]
    appearance = None
    try:
        name = 'HBEDU_%s_%02x%02x%02x' % ((finish,) + tuple(rgb))
        appearance = design.appearances.itemByName(name) or design.appearances.addByCopy(base, name)
        if not set_colour(appearance, rgb) and finish != 'glass':
            appearance = None
    except Exception:
        appearance = None
    cache[key] = appearance
    return appearance


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.DirectDesignType
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        root = design.rootComponent
        tbm = adsk.fusion.TemporaryBRepManager.get()

        comps, colours, failed = {}, {}, []
        bases, coloured, part_index, glass_ok = {}, 0, {}, False
        for item in PARTS:
            module, name, kind, rgb = item[0], item[1], item[2], item[3]
            try:
                if module not in comps:
                    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
                    occ.component.name = module
                    comps[module] = occ.component
                comp = comps[module]
                if kind == 'box':
                    center, size, ldir, wdir = item[4], item[5], item[6], item[7]
                    obb = adsk.core.OrientedBoundingBox3D.create(
                        mm_pt(center), adsk.core.Vector3D.create(*ldir), adsk.core.Vector3D.create(*wdir),
                        size[0] / 10.0, size[1] / 10.0, size[2] / 10.0)
                    temp = tbm.createBox(obb)
                elif kind == 'cyl':
                    base, top, r = item[4], item[5], item[6]
                    temp = tbm.createCylinderOrCone(mm_pt(base), r / 10.0, mm_pt(top), r / 10.0)
                else:
                    base, top, ro, ri, c0, c1 = item[4], item[5], item[6], item[7], item[8], item[9]
                    temp = tbm.createCylinderOrCone(mm_pt(base), ro / 10.0, mm_pt(top), ro / 10.0)
                    hole = tbm.createCylinderOrCone(mm_pt(c0), ri / 10.0, mm_pt(c1), ri / 10.0)
                    tbm.booleanOperation(temp, hole, adsk.fusion.BooleanTypes.DifferenceBooleanType)
                body = comp.bRepBodies.add(temp)
                body.name = name
                finish = 'plastic'
                if COLOR_MODE == 'artifact' and name in ARTIFACT_COLORS:
                    r, g, b, finish = ARTIFACT_COLORS[name]
                    rgb = (r, g, b)
                elif COLOR_MODE == 'module':
                    idx = part_index.get(module, 0); part_index[module] = idx + 1
                    rgb = shade(MODULE_COLORS.get(module, (150, 150, 150)), SHADES[idx % len(SHADES)])
                if 'plastic' not in bases:
                    bases['plastic'] = find_base_appearance(app, body.appearance, 'plastic')
                if finish not in bases:
                    found = find_base_appearance(app, None, finish)
                    bases[finish] = found
                    if finish == 'glass' and found:
                        glass_ok = True
                base = bases.get(finish) or bases['plastic']
                use_finish = finish if bases.get(finish) else 'plastic'
                appearance = make_appearance(design, base, rgb, colours, use_finish) if base else None
                if appearance is None and use_finish != 'plastic' and bases.get('plastic'):
                    appearance = make_appearance(design, bases['plastic'], rgb, colours, 'plastic')
                if appearance:
                    body.appearance = appearance
                    coloured += 1
                if name.startswith('PC_') and not (COLOR_MODE == 'artifact' and glass_ok):
                    body.isLightBulbOn = False   # opaque panels would hide the inside
            except Exception:
                failed.append(name)

        app.activeViewport.fit()
        msg = 'HB-EDU: %d bodies in %d components.' % (len(PARTS) - len(failed), len(comps))
        msg += '\nColoured bodies: %d (mode: %s).' % (coloured, COLOR_MODE)
        if COLOR_MODE == 'artifact' and glass_ok:
            msg += '\nPolycarbonate panels (PC_*) use a clear glass appearance.'
        else:
            msg += '\nPolycarbonate panels (PC_*) are hidden; turn them on in the browser.'
        if failed:
            msg += '\nFailed: ' + ', '.join(failed)
        ui.messageBox(msg)
    except Exception:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
