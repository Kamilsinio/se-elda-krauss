TYPE ST_GVL_IO_DO_RAW :
STRUCT
    // KEB1: lampki S1, S3–S7 i styczniki taśm.
    ctrl_LED_button_open_close_spacer_storage AT %QX0.0 : BOOL; // podświetlenie przycisku "Otwórz/Zamknij magazyn" - załącz, magazyn
    ctrl_LED_button_samples AT %QX0.1 : BOOL; // podświetlenie przycisku "Podaj próbki" - załącz, robot
    ctrl_LED_button_stop_process AT %QX0.2 : BOOL; // podświetlenie procesowego Stop S4 (H4)
    ctrl_LED_button_start_process AT %QX0.3 : BOOL; // podświetlenie przycisku "Rozpocznij pracę/START" - załącz, utils
    ctrl_LED_button_container_ready AT %QX0.4 : BOOL; // podświetlenie przycisku "Pojemnik gotowy" - załącz, załadunek
    ctrl_LED_button_start_emptying_process AT %QX0.5 : BOOL; // podświetlenie przycisku "Opróżnij stację" - załącz, utils
    ctrl_turn_on_top_conveyor AT %QX0.6 : BOOL; // górny transporter - kierunek podawania pustych pojemników do robota - załącz, moduł bufora
    ctrl_turn_on_bottom_conveyor AT %QX0.7 : BOOL; // dolny transporter - kierunek podawanie pełnych pojemników do wyjścia - załącz, moduł rozładunku
    ctrl_turn_on_elevator_conveyor_out AT %QX1.0 : BOOL; // KF33: transporter windy w kierunku rozładunku
    ctrl_turn_on_elevator_conveyor_in AT %QX1.1 : BOOL; // KF34: transporter windy w kierunku robota

    // KEC12: tryb serwisowy windy, zamki, lampka drzwi i wieża.
    ctrl_set_elevator_maintenance_mode AT %QX6.0 : BOOL; // KF601, KEC12/Q0
    ctrl_open_spacer_storage_robot_side_lock AT %QX6.4 : BOOL; // odrygluj zamek osłony magazynu przekładek od strony robota
    ctrl_open_spacer_storage_operator_side_lock AT %QX6.5 : BOOL; // odrygluj zamek osłony magazynu przekładek od strony operatora, magazyn
    ctrl_open_robot_cell_doors_lock AT %QX6.6 : BOOL; // odrygluj zamek drzwi celi robota
    ctrl_reset_robot_cell_doors AT %QX6.7 : BOOL; // RST klamki Euchner drzwi celi robota, utils
    ctrl_robot_cell_doors_LED_open_close AT %QX7.0 : BOOL; // LED przycisku "Otwórz/Zamknij" drzwi celi robota - załącz, utils
    ctrl_turn_on_light_green AT %QX7.2 : BOOL; // Załącz zielone światło na wieży sygnalizacyjnej, utils
    ctrl_turn_on_light_yellow AT %QX7.3 : BOOL; // Załącz żółte światło na wieży sygnalizacyjnej, utils
    ctrl_turn_on_light_red AT %QX7.4 : BOOL; // Załącz czerwone światło na wieży sygnalizacyjnej, utils
    ctrl_turn_on_buzzer AT %QX7.6 : BOOL; // PFA10-5 według potwierdzonej mapy I/O

    // %QX7.1: obwód STO. %QX7.5: czwarty poziom wieży, funkcja do uzgodnienia.
    // KEC11: zapis zezwolen po odbiorze mapowania i polaryzacji w GAP-05.
    ctrl_e67_imm_mould_area_free AT %QX4.0 : BOOL; // KF201
    ctrl_e67_imm_enable_mould_closure AT %QX4.1 : BOOL; // KF202
    ctrl_e67_imm_enable_full_mould_opening AT %QX4.2 : BOOL; // KF203
    ctrl_e67_imm_robot_operation_mode AT %QX4.3 : BOOL; // KF204: HIGH bez robota.
    ctrl_e67_imm_enable_ejector_back AT %QX4.4 : BOOL; // KF205
    ctrl_e67_imm_enable_ejector_forward AT %QX4.5 : BOOL; // KF206
    ctrl_e67_imm_enable_core_1_position_1 AT %QX4.6 : BOOL; // KF207, brak sekwencji BOX.
    ctrl_e67_imm_enable_core_1_position_2 AT %QX4.7 : BOOL; // KF208
    ctrl_e67_imm_enable_core_2_position_1 AT %QX5.0 : BOOL; // KF209
    ctrl_e67_imm_enable_core_2_position_2 AT %QX5.1 : BOOL; // KF210
    ctrl_robot_mould_entry_permit : BOOL; // EtherNet/IP 151 W36.0, FANUC DI[249] Space Function.
END_STRUCT
END_TYPE
