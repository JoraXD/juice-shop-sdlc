// SPDX-License-Identifier: MIT
export const PASSWORD_POLICY_VERSION = 1

const MIN_LENGTH = 12
const COMMON_DENYLIST = ['password', 'admin123', 'qwerty', '12345678', 'letmein', 'juiceshop']

export interface PasswordDecision {
  compliant: boolean
  category: 'POLICY_ACCEPTED' | 'POLICY_DECLINED'
  policyVersion: number
  failures: string[]
}

export function evaluatePassword (password: unknown): PasswordDecision {
  const failures: string[] = []
  if (typeof password !== 'string' || password.length < MIN_LENGTH || password.length > 40) {
    failures.push('length_12_to_40')
  }
  if (typeof password !== 'string' || !/[a-z]/.test(password) || !/[A-Z]/.test(password)) {
    failures.push('mixed_case_required')
  }
  if (typeof password !== 'string' || !/\d/.test(password)) {
    failures.push('digit_required')
  }
  if (typeof password !== 'string' || !/[^A-Za-z0-9]/.test(password)) {
    failures.push('symbol_required')
  }
  if (typeof password === 'string' &&
      COMMON_DENYLIST.some(entry => password.toLowerCase().includes(entry))) {
    failures.push('denylisted_term')
  }
  return {
    compliant: failures.length === 0,
    category: failures.length === 0 ? 'POLICY_ACCEPTED' : 'POLICY_DECLINED',
    policyVersion: PASSWORD_POLICY_VERSION,
    failures
  }
}
