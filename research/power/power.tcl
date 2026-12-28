read_liberty ../cells.lib
read_verilog ../$::env(CORE).v
link_design rv32_core
create_clock -name clk -period 100 [get_ports clk]
set_input_transition 0.05 [all_inputs]
set_load 0.0 [all_outputs]
read_vcd -scope power_tb/dut window.vcd
report_activity_annotation
report_power -digits 7
exit
