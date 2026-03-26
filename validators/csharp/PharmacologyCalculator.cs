// PharmacologyCalculator.cs — CI Validator (C#)
//
// Cross-language verification of the Cockcroft-Gault formula.
// This file is ONLY used in the CI/CD consistency test pipeline.
// It is NOT part of the production runtime.
//
// Usage:
//   dotnet run --project validators/csharp -- <age> <weight> <scr> <sex>
//
// Example:
//   dotnet run --project validators/csharp -- 55 70 1.0 M
//   → 95.5

using System;

namespace PharmacologyValidator
{
    class PharmacologyCalculator
    {
        /// <summary>
        /// Cockcroft-Gault formula.
        /// </summary>
        /// <param name="age">Patient age in years (1–119)</param>
        /// <param name="weight">Weight in kg (positive)</param>
        /// <param name="scr">Serum creatinine in mg/dL (positive)</param>
        /// <param name="sex">"M" or "F" (case-insensitive)</param>
        /// <returns>Estimated CrCl in mL/min, rounded to 2 decimal places</returns>
        public static double CalculateCrCl(double age, double weight, double scr, string sex)
        {
            // Validate
            if (age <= 0 || age >= 120)
                throw new ArgumentException($"Age must be > 0 and < 120. Got: {age}");
            if (weight <= 0)
                throw new ArgumentException($"Weight must be positive. Got: {weight}");
            if (scr <= 0)
                throw new ArgumentException($"SCr must be positive. Got: {scr}");
            if (!sex.Equals("M", StringComparison.OrdinalIgnoreCase) &&
                !sex.Equals("F", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException($"Sex must be 'M' or 'F'. Got: {sex}");

            bool isMale = sex.Equals("M", StringComparison.OrdinalIgnoreCase);
            double baseCrCl = (140 - age) * weight / (72 * scr);
            double crcl = isMale ? baseCrCl : baseCrCl * 0.85;

            return Math.Round(crcl, 2, MidpointRounding.AwayFromZero);
        }

        static int Main(string[] args)
        {
            if (args.Length != 4)
            {
                Console.Error.WriteLine("Usage: PharmacologyCalculator <age> <weight> <scr> <sex>");
                return 1;
            }

            try
            {
                double age    = double.Parse(args[0]);
                double weight = double.Parse(args[1]);
                double scr    = double.Parse(args[2]);
                string sex    = args[3];

                double result = CalculateCrCl(age, weight, scr, sex);
                Console.WriteLine(result);
                return 0;
            }
            catch (FormatException)
            {
                Console.Error.WriteLine("Error: age, weight, and scr must be numbers.");
                return 1;
            }
            catch (ArgumentException ex)
            {
                Console.Error.WriteLine($"Error: {ex.Message}");
                return 1;
            }
        }
    }
}
