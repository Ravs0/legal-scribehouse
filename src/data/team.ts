/**
 * The people on the file. Names and roles confirmed by the firm.
 * Add focus and admissions (bar admissions, past roles) for each person once confirmed, and a photo
 * (a path under /public, e.g. '/team/nikunj-agrawal.jpg'); without one the card shows a neutral frame.
 */
export const PLACEHOLDER = false;

export interface Person {
  name: string;
  role: string;
  base?: string;
  focus?: string;
  admitted?: string;
  photo?: string;
}

export const TEAM: Person[] = [
  { name: 'Nikunj Agrawal', role: 'Co-founder', base: 'India' },
  { name: 'Nimisha Tripathi', role: 'Co-founder', base: 'India' },
  { name: 'Sandarsh Saxena', role: 'Co-founder', base: 'India' },
];
