from os.path import join
from time import localtime, strftime
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font


class WriteOutput(object):
 
    def write_output_full_livsim(self, herd=None, file_name=None):
        # Create the output Excel-file
        add_on = strftime("%Y_%m_%d %H_%M_%S", localtime())
        file_base = 'output_livsim'
        if file_name is None:
            file_name = join('output/', file_base + ' - ' + add_on + '.xlsx')
        workbook = Workbook()
 
        # write summary sheet
        sheet_name = "Summary"
        workbook.create_sheet(sheet_name)
        worksheet = workbook[sheet_name]
 
        output_columns = ['month','id','breed','dam_id','sex','age','animal_stress','bw','death']
        sum_columns = ['change_in_bw','cum_milk_yield','dm_offered','monthly_dm_intake','need_tot_monthly_pot_me','enteric_CH4',
                       'faec_dm','faec_n','faec_k','faec_p','urinary_n','urinary_p','urinary_k',
                       'input_milk_dm']
        summary_page_grand_totals = sum_columns + ['bw']

        sheet_columns = output_columns + sum_columns
        worksheet.append(sheet_columns)
        row_count = 0

        for cattle in herd.cattle:
 
            output_row = []
            outputs = {}
            sums = {}
            indexes = {}

            for col in output_columns:
                outputs[col] = 0

            for col in sum_columns:
                sums[col] = 0
 
            for key in sheet_columns:
                if not key in indexes:
                    indexes[key] = len(output_row)
                    output_row.append('N/A')

            for row in cattle.output_rows:
                for key in row:
                    if key in outputs:
                        outputs[key] = row[key]
                    if key in sums:
                        sums[key] += row[key]
                if 'death' in row and row['death'] != 0:
                    break

            for key in outputs:
                output_row[indexes[key]] = outputs[key]
            for key in sums:
                output_row[indexes[key]] = sums[key]
               
            worksheet.append(output_row)
            row_count = row_count + 1

        worksheet.append([])
        output_row = [''] * len(sheet_columns)
        output_row[0] = 'Totals'
        for key in {el:0 for el in summary_page_grand_totals}:
            colindex = indexes[key] + 1
            output_row[indexes[key]] = "=SUM(" + get_column_letter(colindex) + "2:" + get_column_letter(colindex) + str(row_count+1) + ")"
        worksheet.append(output_row)

        bold_font = Font(color='00000000', bold=True)
        totals_rowidx = worksheet.max_row
        for cell in worksheet["1:1"]:
            cell.font = bold_font
        for cell in worksheet[str(totals_rowidx) + ":" + str(totals_rowidx)]:
            cell.font = bold_font
        self.auto_resize_worksheet_columns(worksheet)

        # write log sheet
        sheet_name = "Log"
        workbook.create_sheet(sheet_name)
        worksheet = workbook[sheet_name]
        for row in herd.rows:
            worksheet.append(row)

        # write cattle sheets

        for cattle in herd.cattle:
            sheet_name = "Cattle" + str(cattle.id)
 
            # create worksheet and make a reference to the worksheet
            workbook.create_sheet(sheet_name)
            worksheet = workbook[sheet_name]
 
            output_columns = cattle.output_columns()
 
            worksheet.append(output_columns)
 
            for row in cattle.output_rows:
                arr = []
 
                for key in output_columns:
                    if key in row:
                        arr.append(row[key])
                    else:
                        if 'id' in row:
                            arr.append('N/A')
                        else:
                            arr.append('')
 
                worksheet.append(arr)
 
            totals_rowidx = worksheet.max_row
            for cell in worksheet["1:1"]:
                cell.font = bold_font
            self.auto_resize_worksheet_columns(worksheet)
 
        workbook.remove(workbook['Sheet'])
        workbook.save(file_name)
        herd.simulation.log("Output written to file \"" + file_name + "\"")
 
    def auto_resize_worksheet_columns(self, worksheet):
        for col in worksheet.columns:
            max_length = 0
            column = col[0].column # get the column name
            for cell in col:
                try: # necessary to avoid error on empty cells
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2) * 1.2
            try:
                # newer versions of openpyxl use the column letter here
                worksheet.column_dimensions[get_column_letter(column)].width = adjusted_width
            except Exception as e:
                # older versions use a column index
                worksheet.column_dimensions[column].width = adjusted_width
 