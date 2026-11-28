import math
import matplotlib.pyplot as plt

# ==========================================
# Input Variables & Setup (Real-World Corrected)
# ==========================================
RPM = 3600  # RPM
base_Volumetric_efficiency = 0.85  
Bore = 3.70  # in.
Stroke = 3.31  # in.
num_cylinder = 8
Compression_ratio = 9.6
Specific_heat_ratio = 1.4  
Air_Fuel_ratio_base = 14.7
Air_Fuel_ratio_supercharged = 11.7
heat_loss_coef = 0.55
Combustion_efficiency = 0.90  
Supercharger_efficiency = 0.65
boost_pressure = 7.5  # psi
Lower_heat_Value = 18230  # Btu/lb

Volumetric_displacement = (math.pi / 4) * (Bore**2) * Stroke * num_cylinder

# Environmental conditions to sweep (Standard ISA Atmosphere matched pairs):
pressures = [8.63, 11.19, 14.7]      # psi (~14,000 ft, ~7,500 ft, Sea Level)
densities = [0.0488, 0.0604, 0.0750] # lb/ft³ (Consistent ISA air densities)

# Establish a fixed baseline friction power at sea-level conditions (approx 10% of sea-level indicated power)
# This keeps friction realistic and constant regardless of altitude!
CFM_sea_base = (Volumetric_displacement * RPM * base_Volumetric_efficiency) / 3456
sea_mass_air = (CFM_sea_base * 0.0750) / 60
sea_fuel = sea_mass_air / Air_Fuel_ratio_base
sea_ind_power = (sea_fuel * Lower_heat_Value * Combustion_efficiency * ((1 - (1 / (Compression_ratio ** (Specific_heat_ratio - 1)))) * heat_loss_coef) * 3600) / 2544.43
constant_friction_loss = sea_ind_power * 0.10 # Flat friction HP loss factor of .10 as friction remains the same across 

# Arrays to store results
base_hp_list, charged_hp_list = [], []
base_sfc_list, charged_sfc_list = [], []
base_eff_list, charged_eff_list = [], []

thermal_efficiency = (1 - (1 / (Compression_ratio ** (Specific_heat_ratio - 1)))) * heat_loss_coef

for P_atm, rho in zip(pressures, densities):
    # --------------------------------------
    # 1. Naturally Aspirated Engine
    # --------------------------------------
    CFM_base = (Volumetric_displacement * RPM * base_Volumetric_efficiency) / 3456  
    base_mass_Air = (CFM_base * rho) / 60  

    fuel_flow_base = base_mass_Air / Air_Fuel_ratio_base  
    thermal_energy_base = fuel_flow_base * Lower_heat_Value  

    indicated_power_base = (
        thermal_energy_base * Combustion_efficiency * thermal_efficiency * 3600
    ) / 2544.43  

    # Use constant friction loss so high altitude suffers realistic pumping/friction penalties
    brake_power_base = indicated_power_base - constant_friction_loss  

    Fuel_consumption_base = (
        (fuel_flow_base * 3600) / brake_power_base
    ) if brake_power_base > 0 else 0  

    base_overall_efficiency = (
        (brake_power_base * 2544.43) / (fuel_flow_base * 3600 * Lower_heat_Value)
    ) * 100  

    # --------------------------------------
    # 2. Supercharged Engine (Consistent Thermodynamic & Pressure Ratio Scaling)
    # --------------------------------------
    MAP = P_atm + boost_pressure  # Manifold Absolute Pressure
    pressure_ratio = MAP / P_atm
   
    # Positive-displacement supercharger flow scales linearly with pressure ratio
    Volumetric_efficiency_charged = base_Volumetric_efficiency * pressure_ratio

    CFM_flow_required_charged = (
        Volumetric_displacement * RPM * Volumetric_efficiency_charged
    ) / 3456  

    Charged_mass_air = (CFM_flow_required_charged * rho) / 60  
    Charged_fuel_flow = Charged_mass_air / Air_Fuel_ratio_supercharged  
    thermal_energy_charged = Charged_fuel_flow * Lower_heat_Value  

    Charged_indicated_power = (
        thermal_energy_charged * Combustion_efficiency * thermal_efficiency * 3600
    ) / 2544.43  

    # Parasitic compressor work scales with ambient inlet airflow (CFM_base) and pressure ratio
    # Using exact isentropic compressor work relation converted to HP
    gamma_term = (Specific_heat_ratio - 1) / Specific_heat_ratio
    Power_loss_charge = (
        (Specific_heat_ratio / (Specific_heat_ratio - 1))
        * (P_atm * 144 * CFM_base)
        * ((pressure_ratio ** gamma_term) - 1)
    ) / (Supercharger_efficiency * 33000)

    Charge_brake_power = Charged_indicated_power - (
        constant_friction_loss + Power_loss_charge
    )  

    Charged_Fuel_consumption = (
        (Charged_fuel_flow * 3600) / Charge_brake_power
    ) if Charge_brake_power > 0 else 0  

    Charge_overall_efficiency = (
        (Charge_brake_power * 2544.43) / (Charged_fuel_flow * 3600 * Lower_heat_Value)
    ) * 100  

    # Append results
    base_hp_list.append(brake_power_base)
    charged_hp_list.append(Charge_brake_power)
    base_sfc_list.append(Fuel_consumption_base)
    charged_sfc_list.append(Charged_Fuel_consumption)
    base_eff_list.append(base_overall_efficiency)
    charged_eff_list.append(Charge_overall_efficiency)

# ==========================================
# Generate 3 Line Plots (Dynamic Axis Scaling)
# ==========================================
fig, axes = plt.subplots(1, 3, figsize=(15, 5), dpi=100)
fig.suptitle('2UZ-FE Engine Performance vs Atmospheric Pressure Sweeps', fontsize=13, fontweight='bold', y=0.98)

# Helper function to automatically pad X and Y axes so points and text never clip
def auto_pad_axes(ax, x_data, y_data_1, y_data_2, y_pad_pct=0.18, x_pad_pct=0.12):
    all_y = y_data_1 + y_data_2
    y_min, y_max = min(all_y), max(all_y)
    y_span = y_max - y_min if y_max != y_min else 1.0
    ax.set_ylim(y_min - y_span * y_pad_pct, y_max + y_span * y_pad_pct)

    x_min, x_max = min(x_data), max(x_data)
    x_span = x_max - x_min if x_max != x_min else 1.0
    ax.set_xlim(x_min - x_span * x_pad_pct, x_max + x_span * x_pad_pct)

# --- Plot 1: Brake Power ---
axes[0].plot(pressures, base_hp_list, 'o--', color='#1f77b4', linewidth=1.5, markersize=6, label='NA (Base)')
axes[0].plot(pressures, charged_hp_list, 's-', color='#d62728', linewidth=1.5, markersize=6, label='Supercharged')
axes[0].set_title('Brake Power vs Pressure', fontsize=11, fontweight='bold', pad=8)
axes[0].set_xlabel('Atmospheric Pressure (psi)', fontsize=9)
axes[0].set_ylabel('Brake Power (HP)', fontsize=9)
axes[0].grid(True, linestyle='--', alpha=0.6)
axes[0].legend(fontsize=8, loc='center right')
auto_pad_axes(axes[0], pressures, base_hp_list, charged_hp_list)

for p, hp_b, hp_c in zip(pressures, base_hp_list, charged_hp_list):
    axes[0].annotate(f'{hp_b:.1f} HP', (p, hp_b), textcoords="offset points", xytext=(0, -14), ha='center', fontsize=8, color='#1f77b4')
    axes[0].annotate(f'{hp_c:.1f} HP', (p, hp_c), textcoords="offset points", xytext=(0, 8), ha='center', fontsize=8, color='#d62728')

# --- Plot 2: Fuel Consumption ---
axes[1].plot(pressures, base_sfc_list, 'o--', color='#1f77b4', linewidth=1.5, markersize=6, label='NA (Base)')
axes[1].plot(pressures, charged_sfc_list, 's-', color='#d62728', linewidth=1.5, markersize=6, label='Supercharged')
axes[1].set_title('Brake Specific Fuel Consumption vs Pressure', fontsize=11, fontweight='bold', pad=8)
axes[1].set_xlabel('Atmospheric Pressure (psi)', fontsize=9)
axes[1].set_ylabel('BSFC (lb / [hp·hr])', fontsize=9)
axes[1].grid(True, linestyle='--', alpha=0.6)
axes[1].legend(fontsize=8, loc='center right')
auto_pad_axes(axes[1], pressures, base_sfc_list, charged_sfc_list)

for p, sfc_b, sfc_c in zip(pressures, base_sfc_list, charged_sfc_list):
    axes[1].annotate(f'{sfc_b:.3f}', (p, sfc_b), textcoords="offset points", xytext=(0, 8), ha='center', fontsize=8, color='#1f77b4')
    axes[1].annotate(f'{sfc_c:.3f}', (p, sfc_c), textcoords="offset points", xytext=(0, -14), ha='center', fontsize=8, color='#d62728')

# --- Plot 3: Overall Efficiency ---
axes[2].plot(pressures, base_eff_list, 'o--', color='#1f77b4', linewidth=1.5, markersize=6, label='NA (Base)')
axes[2].plot(pressures, charged_eff_list, 's-', color='#d62728', linewidth=1.5, markersize=6, label='Supercharged')
axes[2].set_title('Overall Efficiency vs Pressure', fontsize=11, fontweight='bold', pad=8)
axes[2].set_xlabel('Atmospheric Pressure (psi)', fontsize=9)
axes[2].set_ylabel('Overall Efficiency (%)', fontsize=9)
axes[2].grid(True, linestyle='--', alpha=0.6)
axes[2].legend(fontsize=8, loc='center right')
auto_pad_axes(axes[2], pressures, base_eff_list, charged_eff_list)

for p, eff_b, eff_c in zip(pressures, base_eff_list, charged_eff_list):
    axes[2].annotate(f'{eff_b:.2f}%', (p, eff_b), textcoords="offset points", xytext=(0, -14), ha='center', fontsize=8, color='#1f77b4')
    axes[2].annotate(f'{eff_c:.2f}%', (p, eff_c), textcoords="offset points", xytext=(0, 8), ha='center', fontsize=8, color='#d62728')

# Adjust layout padding between subplots and title
plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig('2UZFE_Atmospheric_Sweep_Plots.png', dpi=300, bbox_inches='tight')
plt.show()