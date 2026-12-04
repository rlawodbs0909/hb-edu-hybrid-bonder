"""HB-EDU v3 educational hybrid bonder - Fusion API script (zoned layout: plasma hood, closed wet module,
shielded anneal, bench goniometer outside the enclosure for the lot-start witness coupon).
Builds the concept layout (mm) as one component per module in a new Fusion design.
Run from UTILITIES > ADD-INS > Scripts and Add-Ins."""
import adsk.core, adsk.fusion, traceback

# [module, body name, kind, rgb, ...geometry in mm]
#   box : center, size(x,y,z), length direction, width direction
#   cyl : base point, top point, radius
#   tube: base point, top point, outer radius, inner radius, cut start, cut end
PARTS = [
    ["01_Base_Frame", "Granite_Base_900x540x50", "box", [47, 51, 57], [0.0, 0.0, -25.0], [900.0, 540.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Isolator_1", "cyl", [34, 37, 42], [-400.0, -230.0, -80.0], [-400.0, -230.0, -50.0], 25],
    ["01_Base_Frame", "Isolator_2", "cyl", [34, 37, 42], [400.0, -230.0, -80.0], [400.0, -230.0, -50.0], 25],
    ["01_Base_Frame", "Isolator_3", "cyl", [34, 37, 42], [-400.0, 230.0, -80.0], [-400.0, 230.0, -50.0], 25],
    ["01_Base_Frame", "Isolator_4", "cyl", [34, 37, 42], [400.0, 230.0, -80.0], [400.0, 230.0, -50.0], 25],
    ["01_Base_Frame", "Profile_Post_1_20x20", "box", [198, 204, 212], [-440.0, -260.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Post_2_20x20", "box", [198, 204, 212], [440.0, -260.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Post_3_20x20", "box", [198, 204, 212], [-440.0, 260.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Post_4_20x20", "box", [198, 204, 212], [440.0, 260.0, 230.0], [20.0, 20.0, 460.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Top_Front", "box", [198, 204, 212], [0.0, -260.0, 450.0], [900.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Top_Back", "box", [198, 204, 212], [0.0, 260.0, 450.0], [900.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Top_Left", "box", [198, 204, 212], [-440.0, 0.0, 450.0], [20.0, 540.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Top_Right", "box", [198, 204, 212], [440.0, 0.0, 450.0], [20.0, 540.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Bottom_Front", "box", [198, 204, 212], [0.0, -260.0, 10.0], [900.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Bottom_Back", "box", [198, 204, 212], [0.0, 260.0, 10.0], [900.0, 20.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Bottom_Left", "box", [198, 204, 212], [-440.0, 0.0, 10.0], [20.0, 540.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["01_Base_Frame", "Profile_Bottom_Right", "box", [198, 204, 212], [440.0, 0.0, 10.0], [20.0, 540.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "PC_Panel_Back_t4", "box", [210, 234, 255], [0.0, 260.0, 230.0], [860.0, 4.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "PC_Panel_Left_t4", "box", [210, 234, 255], [-440.0, 0.0, 230.0], [4.0, 500.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "PC_Panel_Right_t4", "box", [210, 234, 255], [440.0, 0.0, 230.0], [4.0, 500.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "PC_Door_Front_t4", "box", [210, 234, 255], [0.0, -260.0, 230.0], [860.0, 4.0, 420.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "Door_Handle", "box", [198, 204, 212], [380.0, -265.0, 230.0], [6.0, 5.0, 80.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "Witness_Hatch_Frame", "box", [108, 116, 128], [-268.0, -261.0, 45.0], [70.0, 6.0, 60.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "HEPA_FFU_Housing", "box", [242, 244, 247], [0.0, 0.0, 485.0], [900.0, 540.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "FFU_Fan_Motor_L", "box", [242, 244, 247], [-220.0, 0.0, 530.0], [200.0, 150.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "FFU_Fan_Motor_R", "box", [242, 244, 247], [220.0, 0.0, 530.0], [200.0, 150.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "Ionizer_Bar", "box", [30, 35, 43], [0.0, -235.0, 430.0], [840.0, 12.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["02_Clean_Enclosure", "Signal_Tower_Pole", "cyl", [198, 204, 212], [420.0, -235.0, 510.0], [420.0, -235.0, 530.0], 6],
    ["02_Clean_Enclosure", "Signal_Tower_Green", "cyl", [29, 143, 74], [420.0, -235.0, 530.0], [420.0, -235.0, 545.0], 9],
    ["02_Clean_Enclosure", "Signal_Tower_Yellow", "cyl", [156, 122, 18], [420.0, -235.0, 545.0], [420.0, -235.0, 560.0], 9],
    ["02_Clean_Enclosure", "Signal_Tower_Red", "cyl", [122, 29, 29], [420.0, -235.0, 560.0], [420.0, -235.0, 575.0], 9],
    ["02_Clean_Enclosure", "Bay_Partition_Front_Rear", "box", [210, 234, 255], [0.0, -80.0, 52.5], [720.0, 6.0, 105.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Die_Tray_Holder", "box", [108, 116, 128], [-268.0, -140.0, 4.0], [90.0, 70.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Edge_Support_Tray_2in", "box", [43, 48, 56], [-268.0, -140.0, 11.0], [51.0, 51.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Spare_Die_1", "box", [74, 86, 112], [-280.0, -152.0, 14.375], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Spare_Die_2", "box", [74, 86, 112], [-256.0, -128.0, 14.375], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Witness_Outbox", "box", [108, 116, 128], [-268.0, -196.0, 4.0], [44.0, 34.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Witness_Outbox_Pad", "box", [43, 48, 56], [-268.0, -196.0, 11.0], [30.0, 26.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_Base", "box", [108, 116, 128], [-170.0, -150.0, 4.0], [60.0, 50.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_UpCamera", "box", [30, 35, 43], [-170.0, -150.0, 23.0], [24.0, 24.0, 30.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_UpLens", "cyl", [16, 21, 28], [-170.0, -150.0, 38.0], [-170.0, -150.0, 48.0], 8],
    ["03_Surface_Prep", "DarkField_Laser_Post_L", "box", [198, 204, 212], [-202.0, -150.0, 30.0], [6.0, 6.0, 52.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_Laser_L", "box", [30, 35, 43], [-198.0, -150.0, 57.0], [20.0, 8.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_Laser_Post_R", "box", [198, 204, 212], [-138.0, -150.0, 30.0], [6.0, 6.0, 52.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "DarkField_Laser_R", "box", [30, 35, 43], [-142.0, -150.0, 57.0], [20.0, 8.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Nozzle_Base", "box", [108, 116, 128], [-30.0, -150.0, 5.0], [50.0, 50.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Nozzle_Body", "cyl", [242, 244, 247], [-30.0, -150.0, 10.0], [-30.0, -150.0, 55.0], 15],
    ["03_Surface_Prep", "Plasma_Nozzle_Tip", "cyl", [199, 123, 68], [-30.0, -150.0, 55.0], [-30.0, -150.0, 62.0], 8],
    ["03_Surface_Prep", "Plasma_Hood_Wall_F", "box", [108, 116, 128], [-30.0, -203.0, 41.0], [140.0, 4.0, 82.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Wall_B", "box", [108, 116, 128], [-30.0, -97.0, 41.0], [140.0, 4.0, 82.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Wall_L", "box", [108, 116, 128], [-98.0, -150.0, 41.0], [4.0, 102.0, 82.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Wall_R", "box", [108, 116, 128], [38.0, -150.0, 41.0], [4.0, 102.0, 82.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Lip_F", "box", [108, 116, 128], [-30.0, -191.5, 84.0], [140.0, 27.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Lip_B", "box", [108, 116, 128], [-30.0, -108.5, 84.0], [140.0, 27.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Lip_L", "box", [108, 116, 128], [-90.0, -150.0, 84.0], [20.0, 56.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Hood_Lip_R", "box", [108, 116, 128], [30.0, -150.0, 84.0], [20.0, 56.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Plasma_Exhaust_Duct", "cyl", [226, 230, 234], [10.0, -120.0, -130.0], [10.0, -120.0, 0.0], 14],
    ["03_Surface_Prep", "Plasma_Gas_Line", "cyl", [226, 230, 234], [-70.0, -120.0, -130.0], [-70.0, -120.0, 10.0], 3],
    ["03_Surface_Prep", "Wet_Module_Wall_F", "box", [233, 237, 242], [150.0, -208.0, 48.0], [150.0, 4.0, 96.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Wall_B", "box", [233, 237, 242], [150.0, -92.0, 48.0], [150.0, 4.0, 96.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Wall_L", "box", [233, 237, 242], [77.0, -150.0, 48.0], [4.0, 112.0, 96.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Wall_R", "box", [233, 237, 242], [223.0, -150.0, 48.0], [4.0, 112.0, 96.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Lid_F", "box", [233, 237, 242], [150.0, -195.5, 98.0], [150.0, 21.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Lid_B", "box", [233, 237, 242], [150.0, -104.5, 98.0], [150.0, 21.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Lid_L", "box", [233, 237, 242], [95.0, -150.0, 98.0], [40.0, 70.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Module_Lid_R", "box", [233, 237, 242], [205.0, -150.0, 98.0], [40.0, 70.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Rinse_Cup_Base", "cyl", [242, 244, 247], [150.0, -150.0, 0.0], [150.0, -150.0, 8.0], 39],
    ["03_Surface_Prep", "Rinse_Cup_Wall", "tube", [233, 237, 242], [150.0, -150.0, 8.0], [150.0, -150.0, 48.0], 36, 33, [150.0, -150.0, 7.5], [150.0, -150.0, 48.5]],
    ["03_Surface_Prep", "DI_Up_Nozzle", "cyl", [226, 230, 234], [150.0, -150.0, 8.0], [150.0, -150.0, 30.0], 2.5],
    ["03_Surface_Prep", "N2_Air_Knife", "box", [30, 35, 43], [150.0, -128.0, 44.0], [50.0, 6.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Wet_Drain", "cyl", [226, 230, 234], [150.0, -180.0, -130.0], [150.0, -180.0, 0.0], 10],
    ["03_Surface_Prep", "Wet_Exhaust_Duct", "cyl", [226, 230, 234], [200.0, -115.0, -130.0], [200.0, -115.0, 0.0], 12],
    ["04_Gantry_BondHead", "Y_Linear_Guide_L", "box", [226, 230, 234], [-400.0, 0.0, 5.0], [15.0, 500.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Motor_Track_L", "box", [30, 35, 43], [-378.0, 0.0, 7.0], [10.0, 480.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Carriage_L", "box", [108, 116, 128], [-400.0, 156.5, 16.0], [30.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Pillar_L", "box", [198, 204, 212], [-400.0, 156.5, 158.5], [40.0, 60.0, 273.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Guide_R", "box", [226, 230, 234], [400.0, 0.0, 5.0], [15.0, 500.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Y_Linear_Motor_Track_R", "box", [30, 35, 43], [378.0, 0.0, 7.0], [10.0, 480.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Carriage_R", "box", [108, 116, 128], [400.0, 156.5, 16.0], [30.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Pillar_R", "box", [198, 204, 212], [400.0, 156.5, 158.5], [40.0, 60.0, 273.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Gantry_Beam", "box", [198, 204, 212], [0.0, 171.5, 340.0], [840.0, 80.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Linear_Guide", "box", [226, 230, 234], [0.0, 128.5, 352.0], [780.0, 6.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Linear_Motor_Track", "box", [30, 35, 43], [0.0, 128.5, 328.0], [760.0, 6.0, 16.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "X_Carriage_Plate", "box", [108, 116, 128], [0.0, 120.5, 340.0], [110.0, 10.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Z_Axis_Body", "box", [30, 35, 43], [0.0, 107.5, 300.0], [50.0, 16.0, 200.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Z_Slide_Plate", "box", [108, 116, 128], [0.0, 95.5, 280.0], [44.0, 8.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "BondHead_Top_Plate", "box", [198, 204, 212], [0.0, 70.0, 281.25], [43.0, 43.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "BondHead_VCM", "cyl", [30, 35, 43], [0.0, 70.0, 242.75], [0.0, 70.0, 278.75], 18],
    ["04_Gantry_BondHead", "BondHead_VCM_Coil", "cyl", [199, 123, 68], [0.0, 70.0, 258.0], [0.0, 70.0, 263.0], 18.5],
    ["04_Gantry_BondHead", "BondHead_LoadCell_20N", "cyl", [42, 100, 200], [0.0, 70.0, 231.75], [0.0, 70.0, 242.75], 12],
    ["04_Gantry_BondHead", "BondHead_Gimbal", "cyl", [226, 230, 234], [0.0, 70.0, 219.75], [0.0, 70.0, 231.75], 7.5],
    ["04_Gantry_BondHead", "BondHead_Shank", "cyl", [226, 230, 234], [0.0, 70.0, 186.75], [0.0, 70.0, 219.75], 4.5],
    ["04_Gantry_BondHead", "BondHead_Die_Bowing_Chuck", "box", [30, 35, 43], [0.0, 70.0, 183.75], [22.0, 22.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["04_Gantry_BondHead", "Cable_Chain_Y", "box", [30, 35, 43], [-300.0, 40.0, 427.5], [40.0, 300.0, 15.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Guide_L", "box", [226, 230, 234], [-69.0, 70.0, 3.5], [10.0, 224.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Guide_R", "box", [226, 230, 234], [69.0, 70.0, 3.5], [10.0, 224.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_Y_Carriage", "box", [198, 204, 212], [0.0, 70.0, 12.0], [206.0, 172.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Guide_F", "box", [226, 230, 234], [0.0, 10.0, 19.5], [198.0, 9.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Guide_B", "box", [226, 230, 234], [0.0, 130.0, 19.5], [198.0, 9.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Stage_X_Carriage", "box", [198, 204, 212], [0.0, 70.0, 26.5], [172.0, 155.0, 9.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Theta_Rotary_Stage", "cyl", [30, 35, 43], [0.0, 70.0, 31.0], [0.0, 70.0, 42.0], 67],
    ["05_Align_Stage", "Piezo_Flexure_Stage", "box", [47, 79, 143], [0.0, 70.0, 45.5], [129.0, 129.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Vacuum_Chuck_Ceramic", "cyl", [240, 238, 232], [0.0, 70.0, 49.0], [0.0, 70.0, 56.0], 47],
    ["05_Align_Stage", "Probe_Column", "box", [198, 204, 212], [-200.0, 110.0, 73.0], [22.0, 26.0, 146.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Rail_Arm", "box", [198, 204, 212], [-200.0, 90.0, 132.5], [12.0, 40.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Rail", "box", [226, 230, 234], [-174.0, 70.0, 132.5], [132.0, 10.0, 7.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Hanger", "box", [108, 116, 128], [-230.0, 70.0, 124.0], [12.0, 12.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Body", "box", [242, 244, 247], [-170.0, 70.0, 112.0], [138.0, 22.0, 14.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Optics", "box", [30, 35, 43], [-112.0, 70.0, 112.0], [31.0, 26.0, 17.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Probe_Lens_Up", "cyl", [16, 21, 28], [-112.0, 70.0, 120.5], [-112.0, 70.0, 127.5], 6],
    ["05_Align_Stage", "Probe_Lens_Down", "cyl", [16, 21, 28], [-112.0, 70.0, 103.5], [-112.0, 70.0, 96.5], 6],
    ["06_IR_Inspection", "IR_Camera_Arm_X", "box", [198, 204, 212], [-67.0, 120.5, 290.0], [40.0, 10.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_IR_Inspection", "IR_Camera_Arm_Y", "box", [198, 204, 212], [-80.0, 95.0, 290.0], [12.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_IR_Inspection", "IR_Camera_Body", "box", [30, 35, 43], [-80.0, 70.0, 262.5], [30.0, 30.0, 45.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_IR_Inspection", "IR_Camera_Band", "box", [138, 28, 28], [-80.0, 70.0, 275.0], [31.0, 31.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["06_IR_Inspection", "IR_Lens", "cyl", [30, 35, 43], [-80.0, 70.0, 220.0], [-80.0, 70.0, 240.0], 9],
    ["06_IR_Inspection", "IR_Window_1300nm", "cyl", [42, 8, 8], [-80.0, 70.0, 218.0], [-80.0, 70.0, 220.0], 8],
    ["07_HMI", "HMI_Arm", "box", [198, 204, 212], [467.0, -257.0, 180.0], [55.0, 5.0, 5.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["07_HMI", "HMI_Touch_Panel_7in", "box", [30, 35, 43], [505.0, -272.0, 180.0], [105.0, 8.0, 69.0], [0.9063, 0.4226, 0.0], [-0.4226, 0.9063, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Chamber_Base", "box", [242, 244, 247], [240.0, 70.0, 20.0], [126.0, 120.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Hot_Plate", "cyl", [240, 238, 232], [240.0, 70.0, 40.0], [240.0, 70.0, 44.0], 47],
    ["08_Anneal_Chamber", "Anneal_Water_Jacket_L", "box", [42, 100, 200], [174.0, 70.0, 18.0], [6.0, 120.0, 36.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Water_Jacket_R", "box", [42, 100, 200], [306.0, 70.0, 18.0], [6.0, 120.0, 36.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Thermal_Shield_Wall", "box", [108, 116, 128], [140.0, 70.0, 50.0], [8.0, 150.0, 100.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Window", "box", [223, 240, 255], [240.0, 70.0, 66.0], [110.0, 110.0, 4.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Wall_F", "box", [198, 204, 212], [240.0, 17.0, 54.0], [110.0, 4.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Wall_B", "box", [198, 204, 212], [240.0, 123.0, 54.0], [110.0, 4.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Wall_L", "box", [198, 204, 212], [187.0, 70.0, 54.0], [4.0, 102.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Wall_R", "box", [198, 204, 212], [293.0, 70.0, 54.0], [4.0, 102.0, 20.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Rail_L", "box", [226, 230, 234], [180.0, 130.0, 48.0], [6.0, 230.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Rail_Post_L", "box", [108, 116, 128], [180.0, 230.0, 22.0], [6.0, 6.0, 44.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Slider_L", "box", [108, 116, 128], [180.0, 70.0, 57.0], [8.0, 20.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Rail_R", "box", [226, 230, 234], [300.0, 130.0, 48.0], [6.0, 230.0, 8.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Rail_Post_R", "box", [108, 116, 128], [300.0, 230.0, 22.0], [6.0, 6.0, 44.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["08_Anneal_Chamber", "Anneal_Lid_Slider_R", "box", [108, 116, 128], [300.0, 70.0, 57.0], [8.0, 20.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Arm_X", "box", [198, 204, 212], [67.0, 120.5, 290.0], [40.0, 10.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Arm_Y", "box", [198, 204, 212], [80.0, 95.0, 290.0], [12.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Z_Cylinder", "box", [30, 35, 43], [80.0, 70.0, 255.0], [24.0, 24.0, 70.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Rod", "cyl", [226, 230, 234], [80.0, 70.0, 137.0], [80.0, 70.0, 280.0], 5],
    ["09_Wafer_Gripper", "Gripper_Crossbar", "box", [108, 116, 128], [80.0, 70.0, 134.0], [100.0, 8.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Ring", "tube", [198, 204, 212], [80.0, 70.0, 125.0], [80.0, 70.0, 131.0], 55, 49, [80.0, 70.0, 124.5], [80.0, 70.0, 131.5]],
    ["09_Wafer_Gripper", "Gripper_Finger_1", "box", [30, 35, 43], [80.0, 122.0, 122.0], [4.0, 4.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Finger_2", "box", [30, 35, 43], [34.9667, 44.0, 122.0], [4.0, 4.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["09_Wafer_Gripper", "Gripper_Finger_3", "box", [30, 35, 43], [125.0333, 44.0, 122.0], [4.0, 4.0, 6.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Base", "box", [108, 116, 128], [600.0, -120.0, -75.0], [190.0, 120.0, 10.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Stage", "box", [198, 204, 212], [600.0, -120.0, -64.0], [50.0, 50.0, 12.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Dispenser", "box", [198, 204, 212], [600.0, -120.0, -15.0], [16.0, 16.0, 50.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Needle", "cyl", [226, 230, 234], [600.0, -120.0, -50.0], [600.0, -120.0, -40.0], 1.0],
    ["10_Lot_Qualification", "Bench_Goniometer_Column", "box", [198, 204, 212], [600.0, -80.0, -25.0], [12.0, 12.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Backlight", "box", [242, 244, 247], [530.0, -120.0, -50.0], [6.0, 40.0, 40.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Camera", "box", [30, 35, 43], [672.0, -120.0, -50.0], [30.0, 26.0, 26.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Bench_Goniometer_Lens", "cyl", [16, 21, 28], [657.0, -120.0, -50.0], [641.0, -120.0, -50.0], 7],
    ["10_Lot_Qualification", "Witness_Coupon_Measured", "box", [74, 86, 112], [600.0, -120.0, -57.625], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Plasma_Generator_Cabinet", "box", [242, 244, 247], [-540.0, -60.0, -5.0], [120.0, 170.0, 150.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Plasma_Gas_Panel_MFC", "box", [108, 116, 128], [-540.0, 110.0, -35.0], [120.0, 110.0, 90.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "Exhaust_Blower", "box", [108, 116, 128], [0.0, 340.0, -25.0], [120.0, 120.0, 110.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["10_Lot_Qualification", "DI_N2_Utility_Box", "box", [242, 244, 247], [540.0, 140.0, -20.0], [120.0, 150.0, 120.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Test_Die_20x20_FaceDown", "box", [74, 86, 112], [-256.0, -152.0, 14.375], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["03_Surface_Prep", "Witness_Coupon_20x20", "box", [90, 72, 200], [-280.0, -128.0, 14.375], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Substrate_Wafer_100mm", "cyl", [74, 86, 112], [0.0, 70.0, 56.0], [0.0, 70.0, 56.525], 50],
    ["05_Align_Stage", "Bonded_Die_1", "box", [74, 86, 112], [-24.0, 70.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    ["05_Align_Stage", "Bonded_Die_2", "box", [74, 86, 112], [24.0, 70.0, 56.9], [20.0, 20.0, 0.75], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
]

# ---------------------------------------------------------------- colours
# 'artifact' : the same colours as the HB-EDU 3D web model (default)
# 'module'   : every module (component) gets its own colour, parts inside it get lighter/darker shades
# 'material' : the simplified material colours stored in PARTS
COLOR_MODE = 'artifact'

ARTIFACT_COLORS = {
    "Granite_Base_900x540x50": [47, 51, 57, "plastic"],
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
    "Witness_Hatch_Frame": [108, 116, 128, "metal"],
    "HEPA_FFU_Housing": [242, 244, 247, "plastic"],
    "FFU_Fan_Motor_L": [242, 244, 247, "plastic"],
    "FFU_Fan_Motor_R": [242, 244, 247, "plastic"],
    "Ionizer_Bar": [30, 35, 43, "plastic"],
    "Signal_Tower_Pole": [198, 204, 212, "metal"],
    "Signal_Tower_Green": [29, 143, 74, "plastic"],
    "Signal_Tower_Yellow": [156, 122, 18, "plastic"],
    "Signal_Tower_Red": [122, 29, 29, "plastic"],
    "Bay_Partition_Front_Rear": [210, 234, 255, "glass"],
    "Die_Tray_Holder": [108, 116, 128, "metal"],
    "Edge_Support_Tray_2in": [43, 48, 56, "plastic"],
    "Spare_Die_1": [74, 86, 112, "plastic"],
    "Spare_Die_2": [74, 86, 112, "plastic"],
    "Witness_Outbox": [108, 116, 128, "metal"],
    "Witness_Outbox_Pad": [43, 48, 56, "plastic"],
    "DarkField_Base": [108, 116, 128, "metal"],
    "DarkField_UpCamera": [30, 35, 43, "plastic"],
    "DarkField_UpLens": [16, 21, 28, "plastic"],
    "DarkField_Laser_Post_L": [198, 204, 212, "metal"],
    "DarkField_Laser_L": [30, 35, 43, "plastic"],
    "DarkField_Laser_Post_R": [198, 204, 212, "metal"],
    "DarkField_Laser_R": [30, 35, 43, "plastic"],
    "Plasma_Nozzle_Base": [108, 116, 128, "metal"],
    "Plasma_Nozzle_Body": [242, 244, 247, "plastic"],
    "Plasma_Nozzle_Tip": [199, 123, 68, "metal"],
    "Plasma_Hood_Wall_F": [108, 116, 128, "metal"],
    "Plasma_Hood_Wall_B": [108, 116, 128, "metal"],
    "Plasma_Hood_Wall_L": [108, 116, 128, "metal"],
    "Plasma_Hood_Wall_R": [108, 116, 128, "metal"],
    "Plasma_Hood_Lip_F": [108, 116, 128, "metal"],
    "Plasma_Hood_Lip_B": [108, 116, 128, "metal"],
    "Plasma_Hood_Lip_L": [108, 116, 128, "metal"],
    "Plasma_Hood_Lip_R": [108, 116, 128, "metal"],
    "Plasma_Exhaust_Duct": [226, 230, 234, "metal"],
    "Plasma_Gas_Line": [226, 230, 234, "metal"],
    "Wet_Module_Wall_F": [233, 237, 242, "plastic"],
    "Wet_Module_Wall_B": [233, 237, 242, "plastic"],
    "Wet_Module_Wall_L": [233, 237, 242, "plastic"],
    "Wet_Module_Wall_R": [233, 237, 242, "plastic"],
    "Wet_Module_Lid_F": [233, 237, 242, "plastic"],
    "Wet_Module_Lid_B": [233, 237, 242, "plastic"],
    "Wet_Module_Lid_L": [233, 237, 242, "plastic"],
    "Wet_Module_Lid_R": [233, 237, 242, "plastic"],
    "Rinse_Cup_Base": [242, 244, 247, "plastic"],
    "Rinse_Cup_Wall": [233, 237, 242, "plastic"],
    "DI_Up_Nozzle": [226, 230, 234, "metal"],
    "N2_Air_Knife": [30, 35, 43, "plastic"],
    "Wet_Drain": [226, 230, 234, "metal"],
    "Wet_Exhaust_Duct": [226, 230, 234, "metal"],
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
    "BondHead_Die_Bowing_Chuck": [30, 35, 43, "plastic"],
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
    "IR_Camera_Arm_X": [198, 204, 212, "metal"],
    "IR_Camera_Arm_Y": [198, 204, 212, "metal"],
    "IR_Camera_Body": [30, 35, 43, "plastic"],
    "IR_Camera_Band": [138, 28, 28, "plastic"],
    "IR_Lens": [30, 35, 43, "plastic"],
    "IR_Window_1300nm": [42, 8, 8, "plastic"],
    "HMI_Arm": [198, 204, 212, "metal"],
    "HMI_Touch_Panel_7in": [30, 35, 43, "plastic"],
    "Anneal_Chamber_Base": [242, 244, 247, "plastic"],
    "Anneal_Hot_Plate": [240, 238, 232, "plastic"],
    "Anneal_Water_Jacket_L": [42, 100, 200, "metal"],
    "Anneal_Water_Jacket_R": [42, 100, 200, "metal"],
    "Thermal_Shield_Wall": [108, 116, 128, "metal"],
    "Anneal_Lid_Window": [223, 240, 255, "glass"],
    "Anneal_Lid_Wall_F": [198, 204, 212, "metal"],
    "Anneal_Lid_Wall_B": [198, 204, 212, "metal"],
    "Anneal_Lid_Wall_L": [198, 204, 212, "metal"],
    "Anneal_Lid_Wall_R": [198, 204, 212, "metal"],
    "Anneal_Lid_Rail_L": [226, 230, 234, "metal"],
    "Anneal_Lid_Rail_Post_L": [108, 116, 128, "metal"],
    "Anneal_Lid_Slider_L": [108, 116, 128, "metal"],
    "Anneal_Lid_Rail_R": [226, 230, 234, "metal"],
    "Anneal_Lid_Rail_Post_R": [108, 116, 128, "metal"],
    "Anneal_Lid_Slider_R": [108, 116, 128, "metal"],
    "Gripper_Arm_X": [198, 204, 212, "metal"],
    "Gripper_Arm_Y": [198, 204, 212, "metal"],
    "Gripper_Z_Cylinder": [30, 35, 43, "plastic"],
    "Gripper_Rod": [226, 230, 234, "metal"],
    "Gripper_Crossbar": [108, 116, 128, "metal"],
    "Gripper_Ring": [198, 204, 212, "metal"],
    "Gripper_Finger_1": [30, 35, 43, "plastic"],
    "Gripper_Finger_2": [30, 35, 43, "plastic"],
    "Gripper_Finger_3": [30, 35, 43, "plastic"],
    "Bench_Goniometer_Base": [108, 116, 128, "metal"],
    "Bench_Goniometer_Stage": [198, 204, 212, "metal"],
    "Bench_Goniometer_Dispenser": [198, 204, 212, "metal"],
    "Bench_Goniometer_Needle": [226, 230, 234, "metal"],
    "Bench_Goniometer_Column": [198, 204, 212, "metal"],
    "Bench_Goniometer_Backlight": [242, 244, 247, "plastic"],
    "Bench_Goniometer_Camera": [30, 35, 43, "plastic"],
    "Bench_Goniometer_Lens": [16, 21, 28, "plastic"],
    "Witness_Coupon_Measured": [74, 86, 112, "plastic"],
    "Plasma_Generator_Cabinet": [242, 244, 247, "plastic"],
    "Plasma_Gas_Panel_MFC": [108, 116, 128, "metal"],
    "Exhaust_Blower": [108, 116, 128, "metal"],
    "DI_N2_Utility_Box": [242, 244, 247, "plastic"],
    "Test_Die_20x20_FaceDown": [74, 86, 112, "plastic"],
    "Witness_Coupon_20x20": [90, 72, 200, "metal"],
    "Substrate_Wafer_100mm": [74, 86, 112, "plastic"],
    "Bonded_Die_1": [74, 86, 112, "plastic"],
    "Bonded_Die_2": [74, 86, 112, "plastic"],
}

MODULE_COLORS = {
    '01_Base_Frame': (110, 120, 135),
    '02_Clean_Enclosure': (70, 165, 230),
    '03_Surface_Prep': (135, 90, 225),
    '04_Gantry_BondHead': (240, 140, 35),
    '05_Align_Stage': (30, 120, 200),
    '06_IR_Inspection': (215, 55, 60),
    '07_HMI': (25, 165, 150),
    '08_Anneal_Chamber': (235, 195, 40),
    '09_Wafer_Gripper': (200, 90, 160),
    '10_Lot_Qualification': (120, 175, 70),
    '10_Lot_Qualification': (120, 175, 70),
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
