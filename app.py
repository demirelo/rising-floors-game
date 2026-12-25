from flask import Flask, render_template, request, jsonify
from simulation import run_simulation, calculate_initial_bonding_curve
import os

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/bonding-curve')
def bonding_curve():
    tier_width = int(request.args.get('tier_width', 10000))
    floor_tokens = int(request.args.get('floor_tokens', 10000))
    initial_lf = float(request.args.get('initial_lf', 10000))
    curve_data = calculate_initial_bonding_curve(tier_width, floor_tokens, initial_lf)
    return jsonify(curve_data)

@app.route('/run', methods=['POST'])
def run():
    params = {
        'slope': float(request.form.get('slope', 2e-5)),
        'tier_width': int(request.form.get('tier_width', 10000)),
        'buy_fee': float(request.form.get('buy_fee', 0.02)),
        'sell_fee': float(request.form.get('sell_fee', 0.035)),
        'borrow_fee': float(request.form.get('borrow_fee', 0.015)),
        'ltv': float(request.form.get('ltv', 0.99)),
        'pulse_drain': float(request.form.get('pulse_drain', 0.04)),
        'num_loopers': int(request.form.get('num_loopers', 20)),
        'num_hodlers': int(request.form.get('num_hodlers', 20)),
        'num_arb_bots': int(request.form.get('num_arb_bots', 10)),
        'simulation_duration': int(request.form.get('simulation_duration', 1440)),
        'initial_usdc_loopers': int(request.form.get('initial_usdc_loopers', 1000)),
        'initial_usdc_hodlers': int(request.form.get('initial_usdc_hodlers', 500)),
        'initial_usdc_arb_bots': int(request.form.get('initial_usdc_arb_bots', 5000)),
        'floor_tokens': float(request.form.get('floor_tokens', 10000)),
        'initial_lf': float(request.form.get('initial_lf', 10000)),
        'floor_fee_rate': float(request.form.get('floor_fee_rate', 55)) / 100,
        'staker_fee_rate': float(request.form.get('staker_fee_rate', 40)) / 100,
        'dev_fee_rate': float(request.form.get('dev_fee_rate', 0.05)),
    }
    try:
        results = run_simulation(params)
        return jsonify(results)
    except Exception as e:
        # It's good practice to log the error
        app.logger.error(f"An error occurred during simulation: {e}")
        # Return a JSON response with an error message
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # The Flask debugger lets anyone who can reach the port run code on this
    # computer. So: this computer only, and debug mode only on request.
    app.run(host='127.0.0.1', port=5001, debug=os.environ.get('DEBUG') == '1')
 