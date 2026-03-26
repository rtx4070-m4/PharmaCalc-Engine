/**
 * PharmacologyCalculator.java — CI Validator (Java)
 *
 * Cross-language verification of the Cockcroft-Gault formula.
 * This script is ONLY used in the CI/CD consistency test pipeline.
 * It is NOT part of the production runtime.
 *
 * Usage:
 *   javac PharmacologyCalculator.java
 *   java  PharmacologyCalculator <age> <weight> <scr> <sex>
 *
 * Example:
 *   java PharmacologyCalculator 55 70 1.0 M
 *   → 95.5
 */
public class PharmacologyCalculator {

    /**
     * Cockcroft-Gault formula.
     *
     * @param age    Patient age in years (must be > 0 and < 120)
     * @param weight Patient weight in kg (must be > 0)
     * @param scr    Serum creatinine in mg/dL (must be > 0)
     * @param sex    "M" or "F" (case-insensitive)
     * @return       Estimated CrCl in mL/min, rounded to 2 decimal places
     */
    public static double calculateCrCl(double age, double weight, double scr, String sex) {
        // Validate inputs
        if (age <= 0 || age >= 120) {
            throw new IllegalArgumentException("Age must be > 0 and < 120. Got: " + age);
        }
        if (weight <= 0) {
            throw new IllegalArgumentException("Weight must be positive. Got: " + weight);
        }
        if (scr <= 0) {
            throw new IllegalArgumentException("SCr must be positive. Got: " + scr);
        }
        if (!sex.equalsIgnoreCase("M") && !sex.equalsIgnoreCase("F")) {
            throw new IllegalArgumentException("Sex must be 'M' or 'F'. Got: " + sex);
        }

        boolean isMale = sex.equalsIgnoreCase("M");
        double baseCrCl = (140 - age) * weight / (72 * scr);
        double crcl = isMale ? baseCrCl : baseCrCl * 0.85;

        // Round to 2 decimal places
        return Math.round(crcl * 100.0) / 100.0;
    }

    public static void main(String[] args) {
        if (args.length != 4) {
            System.err.println("Usage: java PharmacologyCalculator <age> <weight> <scr> <sex>");
            System.exit(1);
        }

        try {
            double age    = Double.parseDouble(args[0]);
            double weight = Double.parseDouble(args[1]);
            double scr    = Double.parseDouble(args[2]);
            String sex    = args[3];

            double result = calculateCrCl(age, weight, scr, sex);
            System.out.println(result);
        } catch (NumberFormatException e) {
            System.err.println("Error: age, weight, and scr must be numbers.");
            System.exit(1);
        } catch (IllegalArgumentException e) {
            System.err.println("Error: " + e.getMessage());
            System.exit(1);
        }
    }
}
