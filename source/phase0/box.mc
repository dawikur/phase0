// Copyright (c) 2026 Dawid Kurek <hello@dawikur.dev>

import Toybox.Lang;
import Toybox.Math;
import Toybox.Test;

module Phase0 {
	class Box {
		var size_x as Lang.Number;
		var size_y as Lang.Number;

		var pos_x as Lang.Number;
		var pos_y as Lang.Number;
		var end_x as Lang.Number;
		var end_y as Lang.Number;

		function initialize(
			_pos_x as Lang.Number,
			_pos_y as Lang.Number,
			_size_x as Lang.Number,
			_size_y as Lang.Number
		) {
			self.size_x = _size_x;
			self.size_y = _size_y;
			self.pos_x = _pos_x;
			self.pos_y = _pos_y;
			self.end_x = _pos_x + _size_x;
			self.end_y = _pos_y + _size_y;
		}

		static function ForY(
			_screen_size_x as Lang.Number,
			_screen_size_y as Lang.Number,
			_is_rectangular as Lang.Boolean,
			_y as Lang.Number,
			_dy as Lang.Number
		) as Box {
			var pos_y = 0;
			var end_y = 0;

			if (_dy < 0) {
				// above
				pos_y = _y + _dy;
				end_y = _y;
			} else {
				// below
				pos_y = _y;
				end_y = _y + _dy;
			}

			var size_y = end_y - pos_y;
			if (_is_rectangular) {
				return new Box(
					Render.SPACING,
					pos_y,
					_screen_size_x - 2 * Render.SPACING,
					size_y
				);
			}

			var size_pos = Math.floor(
				Box.SecondLeg_(_screen_size_y, pos_y) * 2
			).toNumber();
			var size_end = Math.floor(
				Box.SecondLeg_(_screen_size_y, end_y) * 2
			).toNumber();

			var size_x = size_pos < size_end ? size_pos : size_end;
			var pos_x = (_screen_size_x - size_x) / 2;

			return new Box(pos_x, pos_y, size_x, size_y);
		}

		static function SecondLeg_(
			_screen_size as Lang.Number,
			_leg as Lang.Number
		) as Lang.Float {
			var hypotenuse = _screen_size / 2;
			var leg = hypotenuse - _leg; // center of triangle is in the center of screen

			return Math.sqrt(hypotenuse * hypotenuse - leg * leg) as Lang.Float;
		}

		(:test)
		static function SecondLegTest(_logger as Test.Logger) as Lang.Boolean {
			Test.assertEqual(Math.round(Box.SecondLeg_(100, 0)).toNumber(), 0);
			Test.assertEqual(
				Math.round(Box.SecondLeg_(100, 50)).toNumber(),
				50
			);
			Test.assertEqual(
				Math.round(Box.SecondLeg_(100, 25)).toNumber(),
				43
			);

			return true;
		}

		(:test)
		static function ForYTest(_logger as Test.Logger) as Lang.Boolean {
			var is_rectangular = false;
			var below = Box.ForY(100, 100, is_rectangular, 10, 20);
			Test.assertEqual(below.pos_x, 20);
			Test.assertEqual(below.pos_y, 10);
			Test.assertEqual(below.size_x, 60);
			Test.assertEqual(below.size_y, 20);
			Test.assertEqual(below.end_x, 80);
			Test.assertEqual(below.end_y, 30);

			var above = Box.ForY(100, 100, is_rectangular, 60, -20);
			Test.assertEqual(above.pos_x, 1);
			Test.assertEqual(above.pos_y, 40);
			Test.assertEqual(above.size_x, 97);
			Test.assertEqual(above.size_y, 20);
			Test.assertEqual(above.end_x, 98);
			Test.assertEqual(above.end_y, 60);

			return true;
		}

		(:test)
		static function ForYRectangleTest(
			_logger as Test.Logger
		) as Lang.Boolean {
			var is_rectangular = true;
			var top = Box.ForY(320, 360, is_rectangular, 0, 20);
			var bottom = Box.ForY(448, 486, is_rectangular, 486, -20);
			Test.assertEqual(top.pos_x, Render.SPACING);
			Test.assertEqual(top.end_x, 320 - Render.SPACING);
			Test.assertEqual(top.pos_y, 0);
			Test.assertEqual(top.end_y, 20);
			Test.assertEqual(bottom.pos_x, Render.SPACING);
			Test.assertEqual(bottom.end_x, 448 - Render.SPACING);
			Test.assertEqual(bottom.pos_y, 466);
			Test.assertEqual(bottom.end_y, 486);
			return true;
		}
	}
} // module Phase0
