/**
 * Marlin 3D Printer Firmware
 * Copyright (c) 2020 MarlinFirmware [https://github.com/MarlinFirmware/Marlin]
 *
 * Based on Sprinter and grbl.
 * Copyright (c) 2011 Camiel Gubbels / Erik van der Zalm
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 */

/**
 * polargraph.cpp
 */

#include "../inc/MarlinConfig.h"

#if ENABLED(POLARGRAPH)

#include "polargraph.h"
#include "motion.h"

// For homing:
#include "planner.h"
#include "endstops.h"
#include "../lcd/marlinui.h"
#include "../MarlinCore.h"

float segments_per_second; // Initialized by settings.load()

xy_pos_t draw_area_min = { X_MIN_POS, Y_MIN_POS },
         draw_area_max = { X_MAX_POS, Y_MAX_POS };

xy_float_t draw_area_size = { X_MAX_POS - X_MIN_POS, Y_MAX_POS - Y_MIN_POS };

float polargraph_max_belt_len = HYPOT(draw_area_size.x, draw_area_size.y);

#ifndef POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM
  #define POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM 0.0f
  #define POLARGRAPH_LEFT_MOTOR_Y_OFFSET_MM 0.0f
  #define POLARGRAPH_RIGHT_MOTOR_X_OFFSET_MM 0.0f
  #define POLARGRAPH_RIGHT_MOTOR_Y_OFFSET_MM 0.0f
#endif

void inverse_kinematics(const xyz_pos_t &raw) {
  const float left_motor_x =
    draw_area_min.x + POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM;
  const float left_motor_y =
    draw_area_max.y + POLARGRAPH_LEFT_MOTOR_Y_OFFSET_MM;
  const float right_motor_x =
    draw_area_max.x + POLARGRAPH_RIGHT_MOTOR_X_OFFSET_MM;
  const float right_motor_y =
    draw_area_max.y + POLARGRAPH_RIGHT_MOTOR_Y_OFFSET_MM;

  const float left_belt_length =
    HYPOT(raw.x - left_motor_x, raw.y - left_motor_y);
  const float right_belt_length =
    HYPOT(raw.x - right_motor_x, raw.y - right_motor_y);

  delta.set(left_belt_length, right_belt_length, raw.z);
}

#endif // POLARGRAPH
